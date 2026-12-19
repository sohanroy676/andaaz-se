"""Stage 6, vision: one batched model call per step with that step's evidence frames.

Budget: at most MAX_VISION_CALLS calls per video, spent on the steps that need eyes most
(open "until" states and pointed-at amounts first). The model must say `visible: false`
when it cannot see the pan; such items become Ask Dadi questions, never guesses.
"""

from __future__ import annotations

import logging
from pathlib import Path

from andaaz.models import Media, ModelClient, ModelError, ModelUnavailable
from andaaz.pipeline.ingest import IngestError, run_ffmpeg
from andaaz.prompts import render
from andaaz.schemas import (
    CueType,
    EvidenceWindow,
    LabeledUtterance,
    StepVision,
    StepVisionReply,
    Timeline,
    VisionObservation,
)

log = logging.getLogger(__name__)

MAX_FRAMES_PER_CALL = 16
FRAME_HEIGHT = 480


def extract_frame(video: Path, t: float, out: Path, height: int = FRAME_HEIGHT) -> Path:
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        run_ffmpeg(
            [
                "-y",
                "-ss",
                f"{max(t, 0):.2f}",
                "-i",
                str(video),
                "-frames:v",
                "1",
                "-vf",
                f"scale=-2:{height}",
                "-q:v",
                "4",
                str(out),
            ]
        )
        if not out.exists():
            raise IngestError(f"no frame at {t:.2f}s")
    return out


def frame_path(workdir: Path, t: float) -> Path:
    return workdir / "frames" / f"{t:08.2f}.jpg"


def _priority(windows: list[EvidenceWindow], by_id: dict[str, LabeledUtterance]) -> float:
    score = 0.0
    for w in windows:
        if w.cue_type == CueType.UNTIL_STATE:
            score += 3
        elif by_id[w.utterance_id].label.gesture == "quantity":
            score += 2.5
        elif w.cue_type == CueType.QUANTITY:
            score += 2
        else:
            score += 0.5
    return score


def _sanitise(obs: VisionObservation, window: EvidenceWindow) -> VisionObservation:
    data = obs.model_dump()
    if not obs.visible:
        data.update(amount_min=None, amount_max=None, unit=None, state_holds_at=None)
        data["confidence"] = min(obs.confidence, 0.3)
    if obs.state_holds_at is not None and not (
        window.t0 - 1 <= obs.state_holds_at <= window.t1 + 1
    ):
        data["state_holds_at"] = None
    lo, hi = obs.amount_min, obs.amount_max
    if lo is not None and hi is not None and (lo < 0 or hi < lo):
        data.update(amount_min=None, amount_max=None)
    if (lo is None) != (hi is None):
        value = lo if lo is not None else hi
        data.update(amount_min=value, amount_max=value)
    return VisionObservation.model_validate(data)


def run_vision(
    labeled: list[LabeledUtterance],
    timeline: Timeline,
    windows: list[EvidenceWindow],
    video: Path,
    workdir: Path,
    model: ModelClient,
    *,
    max_calls: int,
) -> list[StepVision]:
    by_id = {lu.id: lu for lu in labeled}
    by_step: dict[int, list[EvidenceWindow]] = {}
    for w in windows:
        by_step.setdefault(w.step_n, []).append(w)
    order = sorted(by_step, key=lambda n: _priority(by_step[n], by_id), reverse=True)
    steps = {s.n: s for s in timeline.steps}
    results: list[StepVision] = []
    for calls, n in enumerate(order):
        if calls >= max_calls:
            log.info(
                "Vision budget of %d calls used; %d steps unchecked", max_calls, len(order) - calls
            )
            break
        step = steps[n]
        ws = by_step[n]
        before = round(step.start + 0.5, 2)
        times = sorted({before, *(t for w in ws for t in w.frames)})
        if len(times) > MAX_FRAMES_PER_CALL:
            stride = len(times) / MAX_FRAMES_PER_CALL
            times = [times[int(i * stride)] for i in range(MAX_FRAMES_PER_CALL - 1)] + [times[-1]]
        cues = "\n".join(
            f"- {w.utterance_id} [{w.cue_type.value}] said at {by_id[w.utterance_id].start:.1f}s: "
            f'"{by_id[w.utterance_id].text}"; ingredient={by_id[w.utterance_id].label.ingredient}; '
            f"target_state={by_id[w.utterance_id].label.target_state}; "
            f"window {w.t0:.1f}-{w.t1:.1f}s"
            for w in ws
        )
        prompt = render(
            "vision_step",
            step_n=str(n),
            start=f"{step.start:.1f}",
            end=f"{step.end:.1f}",
            cues=cues,
        )
        try:
            media = [
                Media(
                    data=extract_frame(video, t, frame_path(workdir, t)).read_bytes(),
                    label=f"Frame at {t:.1f}s" + (" (before-frame)" if t == before else ""),
                )
                for t in times
            ]
            reply = model.structured(f"vision:step{n}", prompt, StepVisionReply, media)
        except ModelUnavailable:
            log.info("No vision model for step %d", n)
            continue
        except (ModelError, OSError) as exc:
            log.warning("Vision failed on step %d: %s", n, exc)
            continue
        window_of = {w.utterance_id: w for w in ws}
        observations = [
            _sanitise(o, window_of[o.utterance_id])
            for o in reply.observations
            if o.utterance_id in window_of
        ]
        results.append(
            StepVision(
                step_n=n,
                model=model.used,
                observations=observations,
                heat=reply.heat,
                summary=reply.summary,
            )
        )
    return sorted(results, key=lambda r: r.step_n)
