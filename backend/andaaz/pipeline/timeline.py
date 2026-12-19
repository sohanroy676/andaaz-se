"""Stage 4, timeline (deterministic, no model calls).

Steps start at a cook's ACTION (or a recording cut) and end where the next step on the same
track begins. An action on a different vessel while the current step still waits for an
"until" state goes on a parallel "meanwhile" track. Every UNTIL stays open until a linked
CONFIRM, the next action on the same track, or a recording cut closes it: the state is
searched through the end of the step, never at the moment the words were said.
"""

from __future__ import annotations

import re

from andaaz import lexicon
from andaaz.schemas import (
    CueType,
    LabeledUtterance,
    MediaInfo,
    OpenCondition,
    Prerequisite,
    Step,
    Timeline,
)

MIN_STEP_S = 15.0
AFTER_CUT_S = 10.0


def starts_step(lu: LabeledUtterance) -> bool:
    """An ACTION, or an amount said together with an action verb ("thoda sa ghee daalo")."""
    cue = lu.label.cue_type
    if cue == CueType.ACTION:
        return True
    return cue == CueType.QUANTITY and lexicon.has("action", lu.text)


class _Draft:
    def __init__(self, start: float, track: str, vessel: str | None) -> None:
        self.start = start
        self.track = track
        self.vessel = vessel
        self.utterances: list[LabeledUtterance] = []

    def has_until(self) -> bool:
        return any(u.label.cue_type == CueType.UNTIL_STATE for u in self.utterances)


def _cut_between(cuts: list[float], t0: float, t1: float) -> float | None:
    inside = [c for c in cuts if t0 < c < t1]
    return inside[0] if inside else None


def build_timeline(labeled: list[LabeledUtterance], media: MediaInfo) -> Timeline:
    duration = media.duration
    cuts = sorted(media.cuts)
    drafts: list[_Draft] = []
    main: _Draft | None = None
    side: _Draft | None = None

    for lu in sorted(labeled, key=lambda x: x.start):
        lab = lu.label
        is_action = lab.speaker_role == "cook" and starts_step(lu)
        if is_action:
            if (
                main is not None
                and lab.vessel
                and main.vessel
                and lab.vessel != main.vessel
                and main.has_until()
            ):
                if side is None or side.vessel != lab.vessel:
                    side = _Draft(lu.start, "meanwhile", lab.vessel)
                    drafts.append(side)
                side.utterances.append(lu)
                continue
            new_step = (
                main is None
                or lu.start - main.start >= MIN_STEP_S
                or main.has_until()
                or _cut_between(cuts, main.start, lu.start) is not None
            )
            if new_step:
                main = _Draft(lu.start, "main", lab.vessel or (main.vessel if main else None))
                drafts.append(main)
                side = None
            else:
                assert main is not None
                main.vessel = main.vessel or lab.vessel
            main.utterances.append(lu)
            continue
        if main is None:
            main = _Draft(lu.start, "main", lab.vessel)
            drafts.append(main)
        target = side if (side is not None and lab.vessel and lab.vessel == side.vessel) else main
        target.utterances.append(lu)

    steps = _finalise(drafts, cuts, duration)
    return Timeline(
        duration=duration, steps=steps, cuts=cuts, prerequisites=find_prerequisites(labeled)
    )


def _finalise(drafts: list[_Draft], cuts: list[float], duration: float) -> list[Step]:
    ordered = sorted(drafts, key=lambda d: d.start)
    by_id = {u.id: u for d in ordered for u in d.utterances}
    steps: list[Step] = []
    for n, d in enumerate(ordered, start=1):
        later_same_track = [o.start for o in ordered if o.track == d.track and o.start > d.start]
        later_any = [o.start for o in ordered if o.start > d.start]
        if d.track == "main":
            end = later_same_track[0] if later_same_track else duration
        else:
            end = later_any[0] if later_any else duration
        if end <= d.start:
            end = min(duration, d.start + 1.0)
        conditions = [
            _close(u, by_id, end, cuts, duration)
            for u in d.utterances
            if u.label.cue_type == CueType.UNTIL_STATE
        ]
        steps.append(
            Step(
                n=n,
                start=round(d.start, 2),
                end=round(end, 2),
                track="main" if d.track == "main" else "meanwhile",
                vessel=d.vessel,
                utterance_ids=[u.id for u in d.utterances],
                conditions=conditions,
                spans_cut=_cut_between(cuts, d.start, end) is not None,
            )
        )
    return steps


def _close(
    until: LabeledUtterance,
    by_id: dict[str, LabeledUtterance],
    step_end: float,
    cuts: list[float],
    duration: float,
) -> OpenCondition:
    target = until.label.target_state or until.text
    confirms = [
        u
        for u in by_id.values()
        if u.label.cue_type == CueType.CONFIRM
        and u.label.links_to == until.id
        and u.start >= until.start
    ]
    if confirms:
        c = min(confirms, key=lambda u: u.start)
        return OpenCondition(
            utterance_id=until.id,
            target_state=target,
            start=until.start,
            end=round(min(c.end, step_end), 2),
            closed_by="confirm",
            confirm_id=c.id,
        )
    cut = _cut_between(cuts, until.start, step_end)
    if cut is not None:
        return OpenCondition(
            utterance_id=until.id,
            target_state=target,
            start=until.start,
            end=round(min(cut + AFTER_CUT_S, step_end), 2),
            closed_by="cut",
        )
    closed_by = "video_end" if step_end >= duration else "next_action"
    return OpenCondition(
        utterance_id=until.id,
        target_state=target,
        start=until.start,
        end=round(step_end, 2),
        closed_by=closed_by,
    )


def find_prerequisites(labeled: list[LabeledUtterance]) -> list[Prerequisite]:
    """Ingredients that show up already prepared ("kaddukas ki hui gajar") with no step doing it."""
    prepared: dict[str, str] = lexicon.triggers()["prepared"]
    pattern = lexicon.trigger_pattern("prepared")
    found: dict[str, Prerequisite] = {}
    acted: set[tuple[str, str]] = set()
    for lu in sorted(labeled, key=lambda x: x.start):
        ing = lu.label.ingredient
        if not ing:
            continue
        m = pattern.search(lu.text)
        if m:
            state = prepared.get(m.group(0).lower(), "ready")
            if (ing, state) not in acted and ing not in found:
                found[ing] = Prerequisite(
                    text=f"{ing.capitalize()}, {state} (done before filming)",
                    ingredient=ing,
                    evidence_ts=[round(lu.start, 2)],
                )
        elif lu.label.cue_type == CueType.ACTION:
            verb = lexicon.verb_en(lu.text) or ""
            if re.search(r"grate", verb, re.IGNORECASE):
                acted.add((ing, "grated"))
    return list(found.values())
