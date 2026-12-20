"""HTTP API for the web app.

Flow: POST /api/jobs (metadata + consent) returns a presigned PUT URL; the browser uploads
the video straight to storage; POST /api/jobs/{id}/start runs the pipeline in a worker
thread; the app polls GET /api/jobs/{id}, then reads GET /api/recipes/{id} and posts Ask
Dadi answers. Media is only served through short-lived signed URLs.
"""

from __future__ import annotations

import logging
import shutil
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from andaaz import __version__
from andaaz.db import Store, make_store
from andaaz.demo import make_demo_video, write_demo_transcript
from andaaz.models import ModelError, ModelUnavailable, dump_for_prompt
from andaaz.pipeline.revise import AnswerError
from andaaz.pipeline.runner import FIXTURE_KEY, Pipeline, raw_key
from andaaz.prompts import render
from andaaz.schemas import (
    AnswerBatch,
    ChatReply,
    ChatRequest,
    Job,
    JobMeta,
    JobStatus,
    Recipe,
    Stage,
)
from andaaz.settings import Settings, get_settings
from andaaz.storage import LocalStorage, Storage, make_storage

log = logging.getLogger(__name__)

NO_PRIVATE_MODE = "Private mode needs Amazon Bedrock, which is not set up here"


def show_pipeline_logs() -> None:
    """Uvicorn only prints its own loggers; print ours too, so model calls can be followed."""
    ours = logging.getLogger("andaaz")
    if not ours.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
        ours.addHandler(handler)
    ours.setLevel(logging.INFO)


ALLOWED_EXT = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".3gp"}
ALLOWED_TYPES = {
    "video/mp4",
    "video/quicktime",
    "video/webm",
    "video/x-matroska",
    "video/3gpp",
    "video/x-m4v",
}


def presign_recipe(recipe: Recipe, storage: Storage) -> dict[str, Any]:
    data = recipe.model_dump(mode="json")
    for step in data["steps"]:
        for k in ("before_thumb", "done_thumb", "clip"):
            if step.get(k):
                step[k] = storage.presign_get(step[k])
    for q in data["questions"]:
        for k in ("frame", "clip"):
            if q.get(k):
                q[k] = storage.presign_get(q[k])
    data["video_url"] = storage.presign_get(recipe.video_key) if recipe.video_key else None
    return data


def create_app(
    settings: Settings | None = None,
    storage: Storage | None = None,
    store: Store | None = None,
    pipeline: Pipeline | None = None,
) -> FastAPI:
    show_pipeline_logs()
    settings = settings or get_settings()
    storage = storage or make_storage(settings)
    store = store or make_store(settings)
    pipeline = pipeline or Pipeline(settings, storage, store)
    worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="pipeline")

    app = FastAPI(title="Andaaz Se", version=__version__)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Content-Type"],
    )
    app.state.pipeline = pipeline
    app.state.worker = worker

    def get_job(job_id: str) -> Job:
        try:
            job = store.get_job(job_id)
        except ValueError:
            job = None
        if job is None:
            raise HTTPException(404, "No such job")
        return job

    def get_recipe(recipe_id: str) -> Recipe:
        try:
            recipe = store.get_recipe(recipe_id)
        except ValueError:
            recipe = None
        if recipe is None:
            raise HTTPException(404, "No such recipe")
        return recipe

    def submit(job: Job, fixture: Path | None = None) -> None:
        job = job.model_copy(update={"status": JobStatus.RUNNING, "error": None})
        store.put_job(job)

        def work() -> None:
            try:
                pipeline.run(job.job_id, fixture=fixture)
            except Exception:  # the runner already stored the error on the job
                log.info("job %s ended with an error", job.job_id)

        worker.submit(work)

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {
            "ok": True,
            "version": __version__,
            "model": settings.model,
            "storage": settings.storage,
            "db": settings.db,
            "transcribe": settings.transcribe,
            "private_mode": settings.private_mode_available,
        }

    @app.post("/api/jobs")
    def create_job(meta: JobMeta) -> dict[str, Any]:
        if not meta.consent:
            raise HTTPException(400, "The person filmed must agree before we process the video")
        if meta.private_mode and not settings.private_mode_available:
            raise HTTPException(400, NO_PRIVATE_MODE)
        if Path(meta.filename).suffix.lower() not in ALLOWED_EXT:
            raise HTTPException(400, "Please upload a video file (mp4, mov, webm, mkv, 3gp)")
        if meta.content_type not in ALLOWED_TYPES:
            raise HTTPException(400, f"Unsupported content type {meta.content_type}")
        if meta.size_bytes is not None and meta.size_bytes > settings.max_upload_bytes:
            raise HTTPException(413, "Video is larger than 1 GB")
        job_id = uuid.uuid4().hex[:12]
        job = Job(
            job_id=job_id,
            created=datetime.now(UTC).isoformat(),
            video_key=raw_key(job_id, meta.filename),
            private_mode=meta.private_mode,
            meta=meta,
        )
        store.put_job(job)
        return {
            "job": job.model_dump(mode="json"),
            "upload": storage.presign_put(job.video_key, meta.content_type),
        }

    @app.put("/api/upload/{key:path}")
    async def local_upload(
        key: str, request: Request, expires: int = Query(), sig: str = Query()
    ) -> dict[str, Any]:
        if not isinstance(storage, LocalStorage):
            raise HTTPException(404, "Uploads go to S3 directly")
        ctype = request.headers.get("content-type", "")
        try:
            ok = storage.verify("PUT", key, expires, sig, ctype)
        except ValueError:
            ok = False
        if not ok:
            raise HTTPException(403, "Upload link expired or invalid")
        path = storage.path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        size = 0
        with path.open("wb") as fh:
            async for chunk in request.stream():
                size += len(chunk)
                if size > settings.max_upload_bytes:
                    fh.close()
                    path.unlink(missing_ok=True)
                    raise HTTPException(413, "Video is larger than 1 GB")
                fh.write(chunk)
        return {"ok": True, "bytes": size}

    @app.get("/api/media/{key:path}")
    def local_media(key: str, expires: int = Query(), sig: str = Query()) -> FileResponse:
        if not isinstance(storage, LocalStorage):
            raise HTTPException(404, "Media is served from S3")
        try:
            ok = storage.verify("GET", key, expires, sig)
            path = storage.path(key)
        except ValueError:
            ok = False
        if not ok or not path.is_file():
            raise HTTPException(403, "Link expired or invalid")
        return FileResponse(path)

    @app.post("/api/jobs/{job_id}/start")
    def start(job_id: str) -> dict[str, Any]:
        job = get_job(job_id)
        if job.status == JobStatus.RUNNING:
            raise HTTPException(409, "Already running")
        if not storage.exists(job.video_key):
            raise HTTPException(400, "The video has not been uploaded yet")
        job = job.model_copy(
            update={"stage": Stage.UPLOADED if job.stage == Stage.CREATED else job.stage}
        )
        submit(job)
        return {"ok": True}

    @app.post("/api/jobs/{job_id}/retry")
    def retry(job_id: str) -> dict[str, Any]:
        job = get_job(job_id)
        if job.status != JobStatus.ERROR:
            raise HTTPException(409, "Only a failed job can be retried")
        submit(job)
        return {"ok": True}

    @app.post("/api/jobs/{job_id}/transcript")
    async def upload_fixture(job_id: str, request: Request) -> dict[str, Any]:
        """Dev and demo only (TRANSCRIBE=fixture): attach a transcript JSON to a job."""
        if settings.transcribe != "fixture":
            raise HTTPException(404, "Only available with TRANSCRIBE=fixture")
        get_job(job_id)
        body = await request.body()
        if len(body) > 5_000_000:
            raise HTTPException(413, "Transcript too large")
        storage.put_bytes(FIXTURE_KEY.format(job=job_id), body, "application/json")
        return {"ok": True}

    @app.post("/api/demo")
    def demo(private_mode: bool = False) -> dict[str, Any]:
        """Run the synthetic demo video (no real person, no keys needed)."""
        if private_mode and not settings.private_mode_available:
            raise HTTPException(400, NO_PRIVATE_MODE)
        demo_dir = settings.var_dir / "demo"
        video = demo_dir / "demo.mp4"
        if not video.exists():
            make_demo_video(video)
        transcript = write_demo_transcript(demo_dir / "demo.transcript.json")
        job_id = uuid.uuid4().hex[:12]
        meta = JobMeta(
            cook="Dadi (demo)",
            dish="Gajar ka halwa",
            servings=4,
            private_mode=private_mode,
            consent=True,
            filename="demo.mp4",
        )
        job = Job(
            job_id=job_id,
            created=datetime.now(UTC).isoformat(),
            video_key=raw_key(job_id, "demo.mp4"),
            private_mode=private_mode,
            meta=meta,
        )
        storage.upload_file(job.video_key, video, "video/mp4")
        store.put_job(job)
        submit(job, fixture=transcript)
        return {"job": job.model_dump(mode="json")}

    @app.get("/api/jobs/{job_id}")
    def job_status(job_id: str) -> dict[str, Any]:
        return get_job(job_id).model_dump(mode="json")

    @app.delete("/api/jobs/{job_id}")
    def delete_job(job_id: str) -> dict[str, Any]:
        job = get_job(job_id)
        if job.status == JobStatus.RUNNING:
            raise HTTPException(409, "Wait for the job to finish before deleting it")
        removed = sum(storage.delete_prefix(p) for p in (f"work/{job_id}/", f"clips/{job_id}/"))
        removed += storage.delete_prefix(job.video_key)
        # The working copy on this computer also holds the video, audio and frames.
        if pipeline.workdir(job_id).is_dir():
            shutil.rmtree(pipeline.workdir(job_id))
        store.delete(job_id, job.recipe_id)
        return {"ok": True, "files_removed": removed}

    @app.get("/api/recipes")
    def list_recipes() -> list[dict[str, Any]]:
        return [
            {
                "id": r.id,
                "title": r.title,
                "cook": r.cook,
                "servings": r.servings,
                "ingredients": len(r.ingredients),
                "steps": len(r.steps),
                "pending_questions": sum(1 for q in r.questions if q.answer is None),
                "thumb": storage.presign_get(r.steps[-1].done_thumb)
                if r.steps and r.steps[-1].done_thumb
                else None,
            }
            for r in store.list_recipes()
        ]

    @app.get("/api/recipes/{recipe_id}")
    def recipe(recipe_id: str) -> dict[str, Any]:
        return presign_recipe(get_recipe(recipe_id), storage)

    @app.get("/api/recipes/{recipe_id}/transcript")
    def said(recipe_id: str) -> list[dict[str, Any]]:
        """What was said and when, for the captions beside the video."""
        get_recipe(recipe_id)
        words = pipeline.words_for(recipe_id)
        return [
            {
                "start": u.start,
                "end": u.end,
                "text": u.text,
                "words": [
                    {"start": w.start, "end": w.end, "text": w.text}
                    for w in words
                    if u.start <= w.start < u.end
                ],
            }
            for u in pipeline.labeled_for(recipe_id)
        ]

    @app.post("/api/recipes/{recipe_id}/answers")
    def answers(recipe_id: str, batch: AnswerBatch) -> dict[str, Any]:
        get_recipe(recipe_id)
        try:
            updated = pipeline.answer(recipe_id, batch.answers)
        except AnswerError as exc:
            raise HTTPException(400, str(exc)) from exc
        return presign_recipe(updated, storage)

    @app.post("/api/recipes/{recipe_id}/chat")
    def chat(recipe_id: str, req: ChatRequest) -> ChatReply:
        r = get_recipe(recipe_id)
        step = next((s for s in r.steps if s.n == req.step), None)
        labeled = pipeline.labeled_for(recipe_id)
        if step is not None:
            said = [u.text for u in labeled if step.start <= u.start <= step.end]
        else:
            said = [u.text for u in labeled]
        brief = {
            "title": r.title,
            "ingredients": [
                {
                    "name": i.name,
                    "amount": f"{i.qty.min:g}-{i.qty.max:g} {i.qty.unit}",
                    "said": i.said,
                }
                for i in r.ingredients
            ],
            "steps": [
                {"n": s.n, "text": s.text, "look_for": s.look_for, "sensory": s.sensory}
                for s in r.steps
            ],
        }
        model = pipeline.model_factory(settings, private_mode=r.private_mode)
        prompt = render(
            "chat",
            recipe=dump_for_prompt(brief),
            transcript="\n".join(said)[:4000],
            question=req.question,
        )
        try:
            return model.structured(f"chat:{recipe_id}", prompt, ChatReply)
        except (ModelUnavailable, ModelError):
            if step is not None:
                hints = step.look_for + step.sensory
                text = "From the video: " + (
                    " · ".join(hints) if hints else (step.quote or step.text)
                )
            else:
                text = "I can only answer from this recipe. Try asking about a specific step."
            return ChatReply(answer=text, grounded=False)

    static = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if static.is_dir():
        app.mount("/", StaticFiles(directory=static, html=True), name="web")

    return app


app = create_app()
