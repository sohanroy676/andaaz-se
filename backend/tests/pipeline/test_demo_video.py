"""End to end on the synthetic demo video: ingest, fixture transcript, labels, timeline,
windows, vision (fake), recipe, validator, clips. No network."""

from pathlib import Path
from typing import Any

import pytest
from helpers import FakeModel

from andaaz import models
from andaaz.cli import create_local_job
from andaaz.db import LocalStore
from andaaz.models import Media
from andaaz.pipeline.runner import Pipeline, PipelineError
from andaaz.schemas import Answer, JobMeta, JobStatus, Provenance, Stage
from andaaz.settings import Settings
from andaaz.storage import LocalStorage


def make_pipeline(tmp_path: Path, model: Any, **overrides: Any) -> Pipeline:
    settings = Settings(var_dir=tmp_path, **overrides)
    return Pipeline(
        settings,
        LocalStorage(tmp_path / "storage", "http://test"),
        LocalStore(tmp_path / "db"),
        model_factory=lambda s, private_mode: model,
    )


def vision_reply(prompt: str, media: list[Media]) -> dict[str, Any]:
    """Pretend to see: the ghee amount, and the carrots darkening right after the cut."""
    obs = []
    if "u005" in prompt:
        obs.append(
            {
                "utterance_id": "u005",
                "visible": True,
                "amount_min": 30,
                "amount_max": 45,
                "unit": "ml",
                "confidence": 0.8,
            }
        )
    if "u007" in prompt:
        obs.append(
            {
                "utterance_id": "u007",
                "visible": True,
                "state_holds_at": 76.0,
                "confidence": 0.85,
                "look_for": ["deep orange-red colour"],
            }
        )
    return {"observations": obs, "heat": "low"}


@pytest.fixture
def ran(tmp_path: Path, demo_files: tuple[Path, Path]) -> tuple[Pipeline, Any, FakeModel]:
    model = FakeModel({"vision:": vision_reply})
    p = make_pipeline(tmp_path, model)
    video, transcript = demo_files
    job = create_local_job(
        p, video, JobMeta(dish="Gajar ka halwa", consent=True, filename="demo.mp4")
    )
    return p, p.run(job.job_id, fixture=transcript), model


def test_demo_end_to_end(ran: tuple[Pipeline, Any, FakeModel]) -> None:
    p, recipe, model = ran
    names = [i.name for i in recipe.ingredients]
    assert names[:2] == ["ghee", "carrot"] and {"milk", "sugar", "cardamom", "khoya"} <= set(names)
    ghee = recipe.ingredients[0]
    assert ghee.provenance == Provenance.SEEN and ghee.qty.min == 30

    carrots = recipe.steps[1]
    assert carrots.time_unknown, "the recording was paused during this step"
    assert carrots.done_ts == 76.0 and "deep orange-red colour" in carrots.look_for
    assert recipe.prerequisites[0].ingredient == "carrot"

    for s in recipe.steps:
        assert s.clip and p.storage.exists(s.clip)
        assert s.before_thumb and s.done_thumb
    assert 0 < len(recipe.questions) <= 6
    assert all(q.frame for q in recipe.questions if q.frame_ts is not None)
    assert all(
        task.startswith("vision:step") for task, _ in model.calls if task.startswith("vision")
    )
    assert sum(1 for t, _ in model.calls if t.startswith("vision")) <= 12
    job = p.store.get_job(recipe.id)
    assert job is not None and job.stage == Stage.DONE and job.status == JobStatus.NEEDS_REVIEW


def test_answering_every_question_makes_it_ready(ran: tuple[Pipeline, Any, FakeModel]) -> None:
    p, recipe, _ = ran
    answers = [Answer(question_id=q.id, choice="right") for q in recipe.questions]
    updated = p.answer(recipe.id, answers)
    assert all(q.answer == "right" for q in updated.questions)
    job = p.store.get_job(recipe.id)
    assert job is not None and job.status == JobStatus.READY


def test_vision_budget_is_respected(tmp_path: Path, demo_files: tuple[Path, Path]) -> None:
    model = FakeModel({"vision:": vision_reply})
    p = make_pipeline(tmp_path, model, max_vision_calls=2)
    video, transcript = demo_files
    job = create_local_job(p, video, JobMeta(consent=True))
    p.run(job.job_id, fixture=transcript)
    assert sum(1 for t, _ in model.calls if t.startswith("vision")) == 2


def test_private_mode_never_calls_gemini(
    tmp_path: Path, demo_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Privacy rule: with private_mode the Gemini client is never built or called."""
    providers: list[str] = []

    def fake_structured(
        self: models.StrandsModel,
        task: str,
        prompt: str,
        output: Any,
        media: Any = (),
        tools: Any = (),
    ) -> Any:
        providers.append(self.provider)
        raise models.ModelUnavailable(task)

    monkeypatch.setattr(models.StrandsModel, "structured", fake_structured)
    settings = Settings(var_dir=tmp_path, model="gemini", gemini_api_key="test-not-a-key")
    p = Pipeline(settings, LocalStorage(tmp_path / "s", "http://t"), LocalStore(tmp_path / "db"))
    video, transcript = demo_files
    job = create_local_job(p, video, JobMeta(private_mode=True, consent=True))
    recipe = p.run(job.job_id, fixture=transcript)
    assert recipe.private_mode and providers and set(providers) == {"nova"}


def test_failure_is_recorded_on_the_job_and_retry_resumes(
    tmp_path: Path, demo_files: tuple[Path, Path]
) -> None:
    p = make_pipeline(tmp_path, FakeModel())
    video, transcript = demo_files
    job = create_local_job(p, video, JobMeta(consent=True))
    with pytest.raises(PipelineError) as err:
        p.run(job.job_id)  # TRANSCRIBE=fixture but no fixture given
    assert err.value.stage == Stage.TRANSCRIBE
    failed = p.store.get_job(job.job_id)
    assert failed is not None and failed.status == JobStatus.ERROR and failed.error
    assert p.storage.exists(f"work/{job.job_id}/ingest.json")
    recipe = p.run(job.job_id, fixture=transcript)
    assert recipe.steps


def test_silent_or_too_long_videos_are_rejected(
    tmp_path: Path, demo_files: tuple[Path, Path]
) -> None:
    p = make_pipeline(tmp_path, FakeModel(), max_video_minutes=1)
    video, transcript = demo_files
    job = create_local_job(p, video, JobMeta(consent=True))
    with pytest.raises(PipelineError, match="limit"):
        p.run(job.job_id, fixture=transcript)


def test_gemini_transcription_end_to_end(
    tmp_path: Path, demo_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """TRANSCRIBE=gemini (no AWS): segment-level times from a model still give a full recipe."""
    from andaaz.demo import SCRIPT
    from andaaz.schemas import SpokenSegments

    def fmt(t: float) -> str:
        return f"{int(t) // 60:02d}:{int(t) % 60:02d}"

    segments = SpokenSegments.model_validate(
        {
            "segments": [
                {
                    "start": fmt(start),
                    "end": fmt(start + 5),
                    "speaker": "cook" if spk == "spk_0" else "filmer",
                    "language": "mixed",
                    "text": text,
                }
                for start, spk, _, text in SCRIPT
            ]
        }
    )
    sent: list[bool] = []

    def fake(
        settings: Settings, audio: bytes, mime: str, prompt: str, *, private_mode: bool
    ) -> Any:
        sent.append(private_mode)
        assert audio[:3] in (b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2") and mime == "audio/mp3"
        return segments

    monkeypatch.setattr(models, "gemini_transcribe", fake)
    p = make_pipeline(tmp_path, FakeModel(), transcribe="gemini")
    video, _ = demo_files
    job = create_local_job(p, video, JobMeta(consent=True))
    recipe = p.run(job.job_id)  # no fixture: the transcript comes from "Gemini"
    assert sent == [False]
    names = [i.name for i in recipe.ingredients]
    assert {"ghee", "carrot", "milk", "sugar"} <= set(names)
    assert len(recipe.steps) >= 4
