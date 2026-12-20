"""Stage 7, recipe agent.

Two parts (ADR 0004):
1. `assemble` (deterministic) fixes every amount, time and piece of evidence, applying the
   precedence: Dadi's answer > clear vision (confidence >= 0.7) > a stated amount >
   the lexicon range > a guess. Sources more than 2x apart get low confidence, so they
   become Ask Dadi questions.
2. `write_text` asks a Strands agent (with tools `units_lexicon`, `get_transcript`,
   `get_frames`) for wording only: title, step text in English and Hindi, look-for cues.
   It can never change an amount. Without a model, template wording is used.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from andaaz import lexicon
from andaaz.models import ModelClient, ModelError, ModelUnavailable, dump_for_prompt
from andaaz.prompts import render
from andaaz.schemas import (
    CueType,
    EvidenceWindow,
    Ingredient,
    JobMeta,
    LabeledUtterance,
    MinutesRange,
    Provenance,
    Quantity,
    Recipe,
    RecipeStep,
    RecipeText,
    StepVision,
    Timeline,
    VisionObservation,
)

log = logging.getLogger(__name__)

CLEAR_VISION = 0.7
DISAGREE_RATIO = 2.0
DISAGREE_CONFIDENCE = 0.5
GUESS_CONFIDENCE = 0.3
_RANK = {Provenance.USER: 4, Provenance.SEEN: 3, Provenance.SAID: 2, Provenance.INFERRED: 1}


@dataclass
class Candidate:
    qty: Quantity
    provenance: Provenance
    confidence: float
    evidence_ts: list[float]
    said: str | None = None
    note: str | None = None


@dataclass
class Addition:
    ingredient: str
    step_n: int
    utterances: list[LabeledUtterance] = field(default_factory=list)


def _vision_by_utterance(vision: list[StepVision]) -> dict[str, VisionObservation]:
    return {o.utterance_id: o for sv in vision for o in sv.observations}


def resolve_amount(
    add: Addition,
    obs: dict[str, VisionObservation],
    windows: dict[str, EvidenceWindow],
    katori_ml: float | None,
) -> Candidate:
    """Pick the amount for one addition of one ingredient in one step."""
    said_c: Candidate | None = None
    vague_c: Candidate | None = None
    seen_c: Candidate | None = None
    deictic = False
    for lu in add.utterances:
        parsed = lexicon.parse_amount(lu.label.phrase or lu.text, add.ingredient, katori_ml)
        if parsed is not None:
            c = Candidate(
                parsed.qty, parsed.provenance, parsed.confidence, [round(lu.start, 2)], lu.text
            )
            if parsed.provenance == Provenance.SAID:
                said_c = said_c or c
            else:
                vague_c = vague_c or c
                deictic = deictic or parsed.deictic
        o = obs.get(lu.id)
        if o and o.visible and o.amount_min is not None and o.amount_max is not None and o.unit:
            w = windows.get(lu.id)
            ts = w.frames if w and w.frames else [round(lu.start, 2)]
            c = Candidate(
                Quantity(min=o.amount_min, max=o.amount_max, unit=o.unit),
                Provenance.SEEN,
                o.confidence,
                ts,
                lu.text,
            )
            if seen_c is None or c.confidence > seen_c.confidence:
                seen_c = c
    if seen_c is not None and seen_c.confidence >= CLEAR_VISION:
        chosen = seen_c
    elif said_c is not None:
        chosen = said_c
    elif seen_c is not None and (
        deictic or vague_c is None or seen_c.confidence > vague_c.confidence
    ):
        chosen = seen_c
    elif vague_c is not None:
        chosen = vague_c
    else:
        guess = lexicon.default_amount(add.ingredient)
        ts = [round(add.utterances[0].start, 2)] if add.utterances else []
        said = add.utterances[0].text if add.utterances else None
        chosen = Candidate(
            guess.qty, Provenance.INFERRED, GUESS_CONFIDENCE, ts, said, "No amount said or seen"
        )
    others = [c for c in (seen_c, said_c, vague_c) if c is not None and c is not chosen]
    for other in others:
        r = lexicon.ratio(chosen.qty, other.qty)
        if r is not None and r > DISAGREE_RATIO and other.provenance != Provenance.INFERRED:
            chosen.confidence = min(chosen.confidence, DISAGREE_CONFIDENCE)
            chosen.note = (
                f"Sources disagree: {other.provenance.value} {other.qty.min:g}-{other.qty.max:g} "
                f"{other.qty.unit}"
            )
    return chosen


def collect_additions(labeled: list[LabeledUtterance], timeline: Timeline) -> list[Addition]:
    step_of = {uid: s.n for s in timeline.steps for uid in s.utterance_ids}
    additions: dict[tuple[str, int], Addition] = {}
    for lu in sorted(labeled, key=lambda x: x.start):
        lab = lu.label
        if lab.ingredient is None or lab.speaker_role != "cook" or lab.gesture == "technique":
            continue
        if lab.cue_type not in (CueType.QUANTITY, CueType.ACTION):
            continue
        n = step_of.get(lu.id)
        if n is None:
            continue
        key = (lab.ingredient, n)
        additions.setdefault(key, Addition(lab.ingredient, n)).utterances.append(lu)
    return list(additions.values())


def _sum(cands: list[tuple[int, Candidate]]) -> tuple[Quantity, dict[int, Quantity]]:
    per_step = {n: c.qty for n, c in cands}
    bases = [lexicon.to_base(c.qty) for _, c in cands]
    if len({b[2] for b in bases}) == 1:
        return lexicon.from_base(
            sum(b[0] for b in bases), sum(b[1] for b in bases), bases[0][2]
        ), per_step
    # Mixed units we cannot add (pieces and grams): keep the first, show per-step amounts.
    return cands[0][1].qty, per_step


def build_ingredients(
    labeled: list[LabeledUtterance],
    timeline: Timeline,
    vision: list[StepVision],
    windows: list[EvidenceWindow],
    katori_ml: float | None,
) -> list[Ingredient]:
    obs = _vision_by_utterance(vision)
    win = {w.utterance_id: w for w in windows}
    grouped: dict[str, list[tuple[int, Candidate]]] = {}
    for add in collect_additions(labeled, timeline):
        grouped.setdefault(add.ingredient, []).append(
            (add.step_n, resolve_amount(add, obs, win, katori_ml))
        )
    ingredients = []
    for name, cands in grouped.items():
        qty, per_step = _sum(cands)
        weakest = min((c for _, c in cands), key=lambda c: (_RANK[c.provenance], c.confidence))
        info = lexicon.ingredient_info(name)
        notes = [c.note for _, c in cands if c.note]
        if len(cands) > 1:
            notes.append(
                f"Added in {len(cands)} parts (steps {', '.join(str(n) for n, _ in cands)})"
            )
        ingredients.append(
            Ingredient(
                name=name,
                name_hi=info.get("hi"),
                qty=qty,
                said=" / ".join(dict.fromkeys(c.said for _, c in cands if c.said)) or None,
                provenance=weakest.provenance,
                evidence_ts=sorted({t for _, c in cands for t in c.evidence_ts}),
                confidence=round(min(c.confidence for _, c in cands), 2),
                step_ns=sorted({n for n, _ in cands}),
                notes=notes,
                per_step=per_step if len(cands) > 1 else {},
                scales=bool(info.get("scales", True)),
            )
        )
    impact = {n: float(lexicon.ingredient_info(n)["impact"]) for n in grouped}
    return sorted(ingredients, key=lambda i: min(i.step_ns or [999]) * 10 - impact[i.name])


def _round_half(x: float) -> float:
    return max(0.5, round(x * 2) / 2)


def build_steps(
    labeled: list[LabeledUtterance], timeline: Timeline, vision: list[StepVision]
) -> list[RecipeStep]:
    by_id = {lu.id: lu for lu in labeled}
    obs = _vision_by_utterance(vision)
    vision_of = {sv.step_n: sv for sv in vision}
    steps: list[RecipeStep] = []
    for s in timeline.steps:
        utts = [by_id[u] for u in s.utterance_ids if u in by_id]
        cook = [u for u in utts if u.label.speaker_role == "cook"]
        sentences: list[str] = []
        look_for: list[str] = []
        sensory: list[str] = []
        said_minutes: float | None = None
        for u in cook:
            lab = u.label
            if lab.cue_type in (CueType.ACTION, CueType.QUANTITY) and lab.gesture != "technique":
                # "kaddukas ki hui gajar daal do" is adding grated carrot, not grating it.
                plain = lexicon.trigger_pattern("prepared").sub(" ", u.text)
                verb = lexicon.verb_en(plain) or ("Add" if lab.ingredient else None)
                if verb:
                    obj = lab.ingredient or (f"the {s.vessel}" if s.vessel else "")
                    sentences.append(f"{verb} {obj}".strip() + ".")
            elif lab.gesture == "technique":
                sentences.append("Stir the way the clip shows.")
            elif lab.cue_type == CueType.UNTIL_STATE:
                state = lab.target_state or "the change shown in the clip"
                sentences.append(f"Keep going until: {state}.")
                look_for.append(state)
            elif lab.cue_type == CueType.DURATION and lab.duration_min:
                said_minutes = lab.duration_min
                sentences.append(f"About {lab.duration_min:g} minutes.")
            elif lab.cue_type == CueType.SENSORY:
                sensory.append(u.text)
            elif lab.cue_type == CueType.TIP:
                sentences.append(f'Tip: "{u.text}"')
        for u in utts:
            o = obs.get(u.id)
            if o:
                look_for.extend(o.look_for)
                if o.final_state:
                    look_for.append(o.final_state)
        sv = vision_of.get(s.n)
        heat = (sv.heat if sv else None) or next(
            (h for h in (lexicon.heat_of(u.text) for u in cook) if h), None
        )
        done_ts: float | None = None
        elapsed = s.end - s.start
        for cond in s.conditions:
            o = obs.get(cond.utterance_id)
            done_ts = (
                o.state_holds_at if o and o.visible and o.state_holds_at is not None else cond.end
            )
            elapsed = max(0.0, done_ts - s.start)
        minutes = None
        if not s.spans_cut and elapsed >= 45:
            minutes = MinutesRange(
                min=_round_half(elapsed * 0.8 / 60), max=_round_half(elapsed * 1.2 / 60)
            )
        evidence = sorted(
            {round(u.start, 2) for u in cook} | ({round(done_ts, 2)} if done_ts else set())
        )
        steps.append(
            RecipeStep(
                n=s.n,
                text=" ".join(dict.fromkeys(sentences)) or "Follow along with the clip.",
                quote=" … ".join(u.text for u in cook)[:400] or None,
                start=s.start,
                end=s.end,
                track=s.track,
                look_for=list(dict.fromkeys(x.strip() for x in look_for if x.strip()))[:4],
                sensory=sensory,
                heat=heat,
                minutes=minutes,
                said_minutes=said_minutes,
                time_unknown=s.spans_cut,
                inferred=not cook,
                evidence_ts=evidence,
                done_ts=round(done_ts, 2) if done_ts is not None else None,
            )
        )
    return steps


def assemble(
    job_id: str,
    labeled: list[LabeledUtterance],
    timeline: Timeline,
    windows: list[EvidenceWindow],
    vision: list[StepVision],
    meta: JobMeta,
    *,
    model_name: str,
    languages: list[str],
) -> Recipe:
    return Recipe(
        id=job_id,
        title=meta.dish or "Family recipe",
        cook=meta.cook,
        servings=meta.servings,
        utensil_ml=meta.katori_ml,
        video_duration=timeline.duration,
        prerequisites=timeline.prerequisites,
        ingredients=build_ingredients(labeled, timeline, vision, windows, meta.katori_ml),
        steps=build_steps(labeled, timeline, vision),
        model=model_name,
        private_mode=meta.private_mode,
        language_codes=languages,
    )


_AMOUNT_IN_TEXT = re.compile(
    r"\d+(?:\.\d+)?\s*(?:ml|g|gm|grams?|kg|tsp|tbsp|cups?|chammach|katori|spoons?)\b", re.IGNORECASE
)


def _make_tools(
    labeled: list[LabeledUtterance],
    timeline: Timeline,
    windows: list[EvidenceWindow],
    katori_ml: float | None,
) -> list[Callable[..., Any]]:
    from strands import tool

    @tool
    def units_lexicon(phrase: str, ingredient: str = "") -> str:
        """Convert a household amount phrase (e.g. 'thoda sa', 'do chammach') to a range."""
        log.info("Strands tool call: units_lexicon")
        return json.dumps(lexicon.units_lexicon(phrase, ingredient or None, katori_ml))

    @tool
    def get_transcript(t0: float, t1: float) -> str:
        """What was said between t0 and t1 seconds."""
        log.info("Strands tool call: get_transcript")
        return "\n".join(
            f"{u.start:.1f}s: {u.text}" for u in labeled if u.end >= t0 and u.start <= t1
        )

    @tool
    def get_frames(step_n: int) -> str:
        """Evidence frame timestamps for a step."""
        log.info("Strands tool call: get_frames")
        return json.dumps([w.frames for w in windows if w.step_n == step_n])

    return [units_lexicon, get_transcript, get_frames]


def write_text(
    recipe: Recipe,
    labeled: list[LabeledUtterance],
    timeline: Timeline,
    windows: list[EvidenceWindow],
    model: ModelClient,
    dish: str | None,
) -> Recipe:
    draft: dict[str, Any] = {
        "ingredients": [
            {"name": i.name, "said": i.said, "steps": i.step_ns} for i in recipe.ingredients
        ],
        "steps": [
            {"n": s.n, "text": s.text, "quote": s.quote, "look_for": s.look_for, "track": s.track}
            for s in recipe.steps
        ],
    }
    prompt = render("recipe", dish=dish or "unknown", draft=dump_for_prompt(draft))
    try:
        tools = (
            []
            if model.name in ("offline", "replay")
            else _make_tools(labeled, timeline, windows, recipe.utensil_ml)
        )
        text = model.structured("recipe", prompt, RecipeText, tools=tools)
    except ModelUnavailable:
        return recipe
    except ModelError as exc:
        log.warning("Recipe wording failed, keeping template text: %s", exc)
        return recipe
    return merge_text(recipe, text)


def merge_text(recipe: Recipe, text: RecipeText) -> Recipe:
    """Take wording only. A step text that states a number with a unit is rejected, because
    amounts come from the evidence, not from the writer."""
    out = recipe.model_copy(deep=True)
    if recipe.title == "Family recipe" and text.title.strip():
        out.title = text.title.strip()[:120]
    by_n = {s.n: s for s in text.steps}
    for step in out.steps:
        st = by_n.get(step.n)
        if st is None:
            continue
        if st.text.strip() and not _AMOUNT_IN_TEXT.search(st.text):
            step.text = st.text.strip()
        if st.text_hi and not _AMOUNT_IN_TEXT.search(st.text_hi):
            step.text_hi = st.text_hi.strip()
        extra = [x for x in st.look_for if x.strip()]
        step.look_for = list(dict.fromkeys([*step.look_for, *extra]))[:4]
    for ing in out.ingredients:
        if not ing.name_hi and ing.name in text.names_hi:
            ing.name_hi = text.names_hi[ing.name]
    return out
