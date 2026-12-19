"""Stage 5, evidence windows (deterministic, no model calls). See ADR 0002.

The frame to look at depends on the cue type, never a fixed window around the word:

- QUANTITY, ACTION, gesture: start - 3 s to end + 6 s; top 3 frames by motion x sharpness.
- UNTIL_STATE: utterance start to the condition's end (end of step); one frame every 15 s
  plus 4 dense frames in the last 15 s.
- CONFIRM: +-3 s, added to the linked UNTIL.
- DURATION, SENSORY: no frames (text only).
"""

from __future__ import annotations

from andaaz.schemas import CueType, EvidenceWindow, FrameStat, LabeledUtterance, MediaInfo, Timeline

QTY_BEFORE_S = 3.0
QTY_AFTER_S = 6.0
QTY_FRAMES = 3
UNTIL_SPACING_S = 15.0
UNTIL_DENSE_S = 15.0
UNTIL_DENSE_FRAMES = 4
CONFIRM_S = 3.0
SNAP_S = 1.0


def sharpest_near(t: float, stats: list[FrameStat], within: float = SNAP_S) -> float:
    """Move a sample time to the sharpest analysed frame within `within` seconds (skips steam
    and motion blur). Falls back to `t` when there are no stats."""
    near = [s for s in stats if abs(s.t - t) <= within]
    if not near:
        return round(t, 2)
    return round(max(near, key=lambda s: (s.sharpness, -abs(s.t - t))).t, 2)


def top_frames(t0: float, t1: float, stats: list[FrameStat], k: int) -> list[float]:
    inside = [s for s in stats if t0 <= s.t <= t1]
    if not inside:
        mid = (t0 + t1) / 2
        return [round(mid, 2)]
    max_sharp = max(s.sharpness for s in inside) or 1.0
    max_motion = max(s.motion for s in inside) or 1.0

    def score(s: FrameStat) -> float:
        return (0.2 + s.motion / max_motion) * (0.2 + s.sharpness / max_sharp)

    chosen: list[FrameStat] = []
    for s in sorted(inside, key=score, reverse=True):
        # Spread the picks out so three frames are not the same instant.
        if all(abs(s.t - c.t) >= 1.0 for c in chosen):
            chosen.append(s)
        if len(chosen) == k:
            break
    return sorted(round(c.t, 2) for c in chosen)


def until_frames(t0: float, t1: float, stats: list[FrameStat]) -> list[float]:
    times: list[float] = []
    t = t0
    while t < t1 - UNTIL_DENSE_S:
        times.append(t)
        t += UNTIL_SPACING_S
    dense_start = max(t0, t1 - UNTIL_DENSE_S)
    span = t1 - dense_start
    for i in range(UNTIL_DENSE_FRAMES):
        times.append(dense_start + span * (i + 1) / UNTIL_DENSE_FRAMES)
    snapped = [min(max(sharpest_near(x, stats), t0), t1) for x in times]
    return sorted(set(round(x, 2) for x in snapped))


def _clamp(t: float, duration: float) -> float:
    return round(min(max(t, 0.0), duration), 2)


def build_windows(
    labeled: list[LabeledUtterance], timeline: Timeline, media: MediaInfo
) -> list[EvidenceWindow]:
    duration = media.duration
    stats = media.frame_stats
    step_of = {uid: s for s in timeline.steps for uid in s.utterance_ids}
    windows: dict[str, EvidenceWindow] = {}
    for lu in labeled:
        step = step_of.get(lu.id)
        if step is None:
            continue
        cue = lu.label.cue_type
        if cue in (CueType.QUANTITY, CueType.ACTION):
            t0 = _clamp(lu.start - QTY_BEFORE_S, duration)
            t1 = _clamp(lu.end + QTY_AFTER_S, duration)
            windows[lu.id] = EvidenceWindow(
                utterance_id=lu.id,
                cue_type=cue,
                step_n=step.n,
                t0=t0,
                t1=t1,
                frames=top_frames(t0, t1, stats, QTY_FRAMES),
            )
        elif cue == CueType.UNTIL_STATE:
            cond = next((c for c in step.conditions if c.utterance_id == lu.id), None)
            t0 = _clamp(lu.start, duration)
            t1 = _clamp(cond.end if cond else step.end, duration)
            windows[lu.id] = EvidenceWindow(
                utterance_id=lu.id,
                cue_type=cue,
                step_n=step.n,
                t0=t0,
                t1=max(t1, t0),
                frames=until_frames(t0, max(t1, t0), stats),
            )
    # CONFIRM frames join the UNTIL they close.
    for lu in labeled:
        if lu.label.cue_type != CueType.CONFIRM or not lu.label.links_to:
            continue
        w = windows.get(lu.label.links_to)
        if w is None:
            continue
        t0 = _clamp(lu.start - CONFIRM_S, duration)
        t1 = _clamp(lu.end + CONFIRM_S, duration)
        extra = top_frames(t0, t1, stats, 2)
        w.frames = sorted(set(w.frames) | set(extra))
        w.t1 = max(w.t1, t1)
    return sorted(windows.values(), key=lambda w: (w.step_n, w.t0))
