"""Stage 8, validator (deterministic, no model calls).

Checks that every quantity has a range, a provenance, evidence and a confidence; that every
ingredient is used in a step; that every step has evidence or is marked inferred; and that
all times fall inside the video. Broken items get one repair pass. Then it turns
uncertainty into Ask Dadi questions (confidence below 0.6, at most 6, ranked by impact)
and adds safety notes.
"""

from __future__ import annotations

from andaaz import lexicon
from andaaz.schemas import Question, Recipe, StepVision, Timeline

ASK_BELOW = 0.6
MAX_QUESTIONS = 6
DURATION_MISMATCH = 1.5


def fmt_ts(t: float) -> str:
    m, s = divmod(round(t), 60)
    return f"{m:02d}:{s:02d}"


def _fmt_qty(lo: float, hi: float, unit: str) -> str:
    return f"{lo:g} {unit}" if lo == hi else f"{lo:g}-{hi:g} {unit}"


def repair(recipe: Recipe) -> tuple[Recipe, list[str]]:
    """One deterministic repair pass. Returns the recipe and the problems it found."""
    r = recipe.model_copy(deep=True)
    problems: list[str] = []
    dur = r.video_duration
    step_ns = {s.n for s in r.steps}

    for s in r.steps:
        if dur > 0:
            if s.start > dur or s.end > dur or (s.done_ts is not None and s.done_ts > dur):
                problems.append(f"step {s.n}: time outside the video")
            s.start = min(max(s.start, 0.0), dur)
            s.end = min(max(s.end, s.start), dur)
            if s.done_ts is not None:
                s.done_ts = min(max(s.done_ts, s.start), s.end)
            s.evidence_ts = [t for t in s.evidence_ts if 0 <= t <= dur]
        if not s.evidence_ts and not s.inferred:
            problems.append(f"step {s.n}: no evidence")
            s.inferred = True

    for ing in r.ingredients:
        if dur > 0:
            ing.evidence_ts = [t for t in ing.evidence_ts if 0 <= t <= dur]
        ing.step_ns = [n for n in ing.step_ns if n in step_ns]
        if not ing.step_ns:
            problems.append(f"{ing.name}: not used in any step")
            first = ing.evidence_ts[0] if ing.evidence_ts else None
            host = next(
                (s for s in r.steps if first is not None and s.start <= first <= s.end), None
            )
            if host is not None:
                ing.step_ns = [host.n]
        if not ing.evidence_ts:
            problems.append(f"{ing.name}: no evidence timestamp")
            host = next((s for s in r.steps if s.n in ing.step_ns), None)
            if host is not None:
                ing.evidence_ts = [host.start]
            ing.confidence = min(ing.confidence, 0.3)
    return r, problems


def build_questions(recipe: Recipe, timeline: Timeline, vision: list[StepVision]) -> list[Question]:
    answered = {q.id: q for q in recipe.questions if q.answer is not None}
    seen_states = {
        o.utterance_id
        for sv in vision
        for o in sv.observations
        if o.visible and o.state_holds_at is not None and o.confidence >= ASK_BELOW
    }
    candidates: list[Question] = []
    for ing in recipe.ingredients:
        qid = f"qty-{ing.name.replace(' ', '-')}"
        if ing.user_confirmed or qid in answered or ing.confidence >= ASK_BELOW:
            continue
        t = ing.evidence_ts[0] if ing.evidence_ts else None
        said = (ing.said or "").rstrip(" .।")
        where = f'At {fmt_ts(t)} she said "{said}". ' if t is not None and said else ""
        hi = f" ({ing.name_hi})" if ing.name_hi else ""
        amount = _fmt_qty(ing.qty.min, ing.qty.max, ing.qty.unit)
        candidates.append(
            Question(
                id=qid,
                kind="quantity",
                target=ing.name,
                text=f"{where}How much {ing.name}{hi}? It looks like {amount}. Right?",
                text_hi=f"{ing.name_hi or ing.name} कितना? लगभग {amount}। सही है?",
                frame_ts=t,
                impact=round(
                    float(lexicon.ingredient_info(ing.name)["impact"]) * (1.0 - ing.confidence)
                    + 0.2,
                    3,
                ),
            )
        )
    steps = {s.n: s for s in recipe.steps}
    for ts in timeline.steps:
        st = steps.get(ts.n)
        if st is None or st.user_confirmed:
            continue
        for cond in ts.conditions:
            qid = f"until-{ts.n}-{cond.utterance_id}"
            if qid in answered or cond.utterance_id in seen_states:
                continue
            candidates.append(
                Question(
                    id=qid,
                    kind="until",
                    target=str(ts.n),
                    text=f'Step {ts.n}: is this what "{cond.target_state}" looks like?',
                    text_hi=f'स्टेप {ts.n}: क्या "{cond.target_state}" ऐसा दिखता है?',
                    frame_ts=st.done_ts if st.done_ts is not None else cond.end,
                    impact=0.75,
                    options=["right", "dont_know"],
                )
            )
        if st.said_minutes and st.minutes and not st.time_unknown:
            seen = (st.minutes.min + st.minutes.max) / 2
            ratio = max(seen / st.said_minutes, st.said_minutes / seen)
            qid = f"time-{ts.n}"
            if ratio > DURATION_MISMATCH and qid not in answered:
                candidates.append(
                    Question(
                        id=qid,
                        kind="duration",
                        target=str(ts.n),
                        text=(
                            f"Step {ts.n}: she said about {st.said_minutes:g} minutes, the video "
                            f"shows about {seen:g}. Is about {seen:g} right?"
                        ),
                        frame_ts=st.done_ts,
                        impact=0.5,
                    )
                )
    candidates.sort(key=lambda q: q.impact, reverse=True)
    return [*answered.values(), *candidates[:MAX_QUESTIONS]]


def validate(recipe: Recipe, timeline: Timeline, vision: list[StepVision]) -> Recipe:
    r, _ = repair(recipe)
    _, remaining = repair(r)
    r.warnings = [w for w in r.warnings if not w.startswith("Check:")]
    r.warnings += [f"Check: {p}" for p in remaining]
    r.questions = build_questions(r, timeline, vision)
    asked = {q.target for q in r.questions if q.kind == "quantity"}
    unasked = [
        i.name
        for i in r.ingredients
        if i.confidence < ASK_BELOW and not i.user_confirmed and i.name not in asked
    ]
    r.warnings = [w for w in r.warnings if not w.startswith("Unconfirmed estimates")]
    if unasked:
        r.warnings.append(f"Unconfirmed estimates (not asked, lower impact): {', '.join(unasked)}")
    if any(s.time_unknown for s in r.steps):
        r.warnings = [w for w in r.warnings if not w.startswith("Recording was paused")]
        r.warnings.append("Recording was paused during a step; go by look, not by time, there.")
    texts = (
        [i.name for i in r.ingredients]
        + [s.quote or "" for s in r.steps]
        + [s.text for s in r.steps]
    )
    r.safety = lexicon.safety_notes(texts)
    r.eval = {
        "confirmed": sum(1 for i in r.ingredients if i.user_confirmed),
        "total": len(r.ingredients),
    }
    return r


def pending_questions(recipe: Recipe) -> list[Question]:
    return [q for q in recipe.questions if q.answer is None]
