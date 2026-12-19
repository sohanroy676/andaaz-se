"""Stage 9, clips (deterministic, no model calls).

For every step: Start and Done thumbnails and a 4 s muted H.264 loop of the done moment
("it should look like this"). Question frames for Ask Dadi too. Files go to storage under
`clips/{job}/`; the recipe keeps storage keys, and the API turns them into short-lived
signed URLs when it serves the recipe.
"""

from __future__ import annotations

import logging
from pathlib import Path

from andaaz.pipeline.ingest import IngestError, run_ffmpeg
from andaaz.pipeline.vision import extract_frame
from andaaz.schemas import Recipe
from andaaz.storage import Storage

log = logging.getLogger(__name__)

CLIP_S = 4.0
THUMB_HEIGHT = 360
CLIP_HEIGHT = 480


def make_clip(video: Path, center: float, duration: float, out: Path) -> Path:
    start = max(0.0, min(center - CLIP_S / 2, max(duration - CLIP_S, 0.0)))
    out.parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg(
        [
            "-y",
            "-ss",
            f"{start:.2f}",
            "-i",
            str(video),
            "-t",
            f"{CLIP_S:.1f}",
            "-an",
            "-vf",
            f"scale=-2:{CLIP_HEIGHT}",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "28",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out),
        ]
    )
    return out


def _done_time(step_end: float, done_ts: float | None, evidence: list[float]) -> float:
    if done_ts is not None:
        return done_ts
    if evidence:
        return evidence[-1] + 2.0
    return max(step_end - 1.0, 0.0)


def make_clips(recipe: Recipe, video: Path, workdir: Path, storage: Storage, job_id: str) -> Recipe:
    r = recipe.model_copy(deep=True)
    out = workdir / "clips"
    prefix = f"clips/{job_id}"
    dur = r.video_duration
    for s in r.steps:
        try:
            before_t = min(s.start + 0.5, max(dur - 0.2, 0.0))
            done_t = min(_done_time(s.end, s.done_ts, s.evidence_ts), max(dur - 0.2, 0.0))
            before = extract_frame(video, before_t, out / f"step{s.n}_before.jpg", THUMB_HEIGHT)
            done = extract_frame(video, done_t, out / f"step{s.n}_done.jpg", THUMB_HEIGHT)
            clip = make_clip(video, done_t, dur, out / f"step{s.n}_done.mp4")
            for path, kind, ctype in (
                (before, "before_thumb", "image/jpeg"),
                (done, "done_thumb", "image/jpeg"),
                (clip, "clip", "video/mp4"),
            ):
                key = f"{prefix}/{path.name}"
                storage.upload_file(key, path, ctype)
                setattr(s, kind, key)
        except IngestError as exc:
            # A missing clip must not sink the recipe; the step still has its quote and text.
            log.warning("Clip for step %d failed: %s", s.n, exc)
            s.notes.append("No clip available for this step")
    for q in r.questions:
        if q.frame_ts is None:
            continue
        try:
            path = extract_frame(
                video, min(q.frame_ts, max(dur - 0.2, 0.0)), out / f"{q.id}.jpg", THUMB_HEIGHT
            )
            q.frame = f"{prefix}/{path.name}"
            storage.upload_file(q.frame, path, "image/jpeg")
            if q.kind == "until":
                step = next((s for s in r.steps if str(s.n) == q.target), None)
                q.clip = step.clip if step else None
        except IngestError as exc:
            log.warning("Question frame %s failed: %s", q.id, exc)
    return r
