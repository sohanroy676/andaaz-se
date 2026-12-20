"""Runs the stages in order. Each stage saves its output under `work/{job}/` so a failed or
changed stage can be rerun alone, and a retry resumes where the job stopped."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel, TypeAdapter

from andaaz.db import Store
from andaaz.models import ModelClient, get_model
from andaaz.pipeline import (
    agent,
    clips,
    timeline,
    transcribe,
    utterances,
    validate,
    vision,
    windows,
)
from andaaz.pipeline.ingest import ingest
from andaaz.pipeline.revise import apply_answers
from andaaz.schemas import (
    Answer,
    EvidenceWindow,
    Job,
    JobStatus,
    LabeledUtterance,
    MediaInfo,
    Recipe,
    Stage,
    StepVision,
    Timeline,
    Transcript,
    Word,
)
from andaaz.settings import Settings
from andaaz.storage import Storage

log = logging.getLogger(__name__)
T = TypeVar("T")

FIXTURE_KEY = "work/{job}/transcript.fixture.json"


class PipelineError(Exception):
    def __init__(self, stage: Stage, message: str) -> None:
        super().__init__(message)
        self.stage = stage


def raw_key(job_id: str, filename: str) -> str:
    ext = Path(filename).suffix.lower().lstrip(".")
    ext = ext if ext in {"mp4", "mov", "m4v", "webm", "mkv", "3gp"} else "mp4"
    return f"raw/{job_id}.{ext}"


class Pipeline:
    def __init__(
        self,
        settings: Settings,
        storage: Storage,
        store: Store,
        model_factory: Callable[..., ModelClient] = get_model,
    ) -> None:
        self.settings = settings
        self.storage = storage
        self.store = store
        self.model_factory = model_factory

    def workdir(self, job_id: str) -> Path:
        return self.settings.var_dir / "jobs" / job_id

    # ---- persistence of stage outputs ----

    def _key(self, job_id: str, stage: Stage) -> str:
        return f"work/{job_id}/{stage.value}.json"

    def _save(self, job_id: str, stage: Stage, value: Any) -> None:
        self.storage.put_bytes(self._key(job_id, stage), dump(value).encode(), "application/json")

    def _load(self, job_id: str, stage: Stage, kind: Any) -> Any | None:
        key = self._key(job_id, stage)
        if not self.storage.exists(key):
            return None
        return TypeAdapter(kind).validate_json(self.storage.get_bytes(key))

    def _set(self, job: Job, **changes: Any) -> Job:
        job = job.model_copy(update=changes)
        self.store.put_job(job)
        return job

    # ---- the pipeline ----

    def run(self, job_id: str, *, fixture: Path | None = None) -> Recipe:
        job = self.store.get_job(job_id)
        if job is None:
            raise KeyError(job_id)
        job = self._set(job, status=JobStatus.RUNNING, error=None)
        stage = Stage.INGEST
        try:
            model = self.model_factory(self.settings, private_mode=job.private_mode)
            work = self.workdir(job_id)
            work.mkdir(parents=True, exist_ok=True)

            job = self._set(job, stage=stage)
            media: MediaInfo | None = self._load(job_id, stage, MediaInfo)
            if media is None or not Path(media.video_path).exists():
                src = work / Path(job.video_key).name
                if not src.exists():
                    self.storage.download_file(job.video_key, src)
                media = ingest(src, work, max_minutes=self.settings.max_video_minutes)
                self.storage.upload_file(
                    f"work/{job_id}/video.mp4", Path(media.video_path), "video/mp4"
                )
                self._save(job_id, stage, media)

            stage = Stage.TRANSCRIBE
            job = self._set(job, stage=stage)
            tx: Transcript | None = self._load(job_id, stage, Transcript)
            if tx is None:
                fx = fixture or self._job_fixture(job_id, work)
                tx = transcribe.transcribe(
                    Path(media.audio_path),
                    job_id,
                    self.settings,
                    self.storage,
                    fixture=fx,
                    private_mode=job.private_mode,
                    duration=media.duration,
                )
                self._save(job_id, stage, tx)

            stage = Stage.UTTERANCES
            job = self._set(job, stage=stage)
            labeled: list[LabeledUtterance] | None = self._load(
                job_id, stage, list[LabeledUtterance]
            )
            if labeled is None:
                labeled = utterances.label(utterances.split(tx), tx, model)
                self._save(job_id, stage, labeled)

            stage = Stage.TIMELINE
            job = self._set(job, stage=stage)
            tl = timeline.build_timeline(labeled, media)
            self._save(job_id, stage, tl)

            stage = Stage.WINDOWS
            job = self._set(job, stage=stage)
            wins = windows.build_windows(labeled, tl, media)
            self._save(job_id, stage, wins)

            stage = Stage.VISION
            job = self._set(job, stage=stage)
            vis: list[StepVision] | None = self._load(job_id, stage, list[StepVision])
            if vis is None:
                vis = vision.run_vision(
                    labeled,
                    tl,
                    wins,
                    Path(media.video_path),
                    work,
                    model,
                    max_calls=self.settings.max_vision_calls,
                )
                self._save(job_id, stage, vis)

            stage = Stage.AGENT
            job = self._set(job, stage=stage)
            recipe = agent.assemble(
                job_id,
                labeled,
                tl,
                wins,
                vis,
                job.meta,
                model_name=model.used,
                languages=tx.languages,
            )
            recipe = agent.write_text(recipe, labeled, tl, wins, model, job.meta.dish)
            recipe.model = model.used
            recipe.video_key = f"work/{job_id}/video.mp4"

            stage = Stage.VALIDATE
            job = self._set(job, stage=stage)
            recipe = validate.validate(recipe, tl, vis)

            stage = Stage.CLIPS
            job = self._set(job, stage=stage)
            recipe = clips.make_clips(recipe, Path(media.video_path), work, self.storage, job_id)

            self.store.put_recipe(recipe)
            status = (
                JobStatus.NEEDS_REVIEW if validate.pending_questions(recipe) else JobStatus.READY
            )
            self._set(job, stage=Stage.DONE, status=status, recipe_id=recipe.id)
            return recipe
        except Exception as exc:
            log.exception("Job %s failed at %s", job_id, stage.value)
            self._set(job, status=JobStatus.ERROR, error=f"{stage.value}: {exc}"[:500])
            raise PipelineError(stage, str(exc)) from exc

    def _job_fixture(self, job_id: str, work: Path) -> Path | None:
        key = FIXTURE_KEY.format(job=job_id)
        if self.storage.exists(key):
            path = work / "transcript.fixture.json"
            path.write_bytes(self.storage.get_bytes(key))
            return path
        return None

    def answer(self, recipe_id: str, answers: list[Answer]) -> Recipe:
        recipe = self.store.get_recipe(recipe_id)
        if recipe is None:
            raise KeyError(recipe_id)
        updated = apply_answers(recipe, answers)
        tl: Timeline | None = self._load(recipe_id, Stage.TIMELINE, Timeline)
        vis: list[StepVision] = self._load(recipe_id, Stage.VISION, list[StepVision]) or []
        if tl is not None:
            updated = validate.validate(updated, tl, vis)
        self.store.put_recipe(updated)
        job = self.store.get_job(recipe_id)
        if job is not None:
            status = (
                JobStatus.NEEDS_REVIEW if validate.pending_questions(updated) else JobStatus.READY
            )
            self._set(job, status=status)
        return updated

    def windows_for(self, job_id: str) -> list[EvidenceWindow]:
        return self._load(job_id, Stage.WINDOWS, list[EvidenceWindow]) or []

    def labeled_for(self, job_id: str) -> list[LabeledUtterance]:
        return self._load(job_id, Stage.UTTERANCES, list[LabeledUtterance]) or []

    def words_for(self, job_id: str) -> list[Word]:
        tx: Transcript | None = self._load(job_id, Stage.TRANSCRIBE, Transcript)
        return tx.words if tx else []


def dump(value: BaseModel | list[Any]) -> str:
    if isinstance(value, BaseModel):
        return value.model_dump_json(indent=2)
    return json.dumps([v.model_dump(mode="json") for v in value], indent=2, ensure_ascii=False)
