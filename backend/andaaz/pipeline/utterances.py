"""Stage 3, utterances.

Split the words at pauses, speaker changes and sentence ends, merge unfinished clauses
("jab tak ...", trailing "na"), then label each utterance with one batched LLM call.
A regex labeller over Devanagari and Roman triggers is the fallback when no model is
available and the cross-check for what the LLM misses. Linking (a CONFIRM to its UNTIL,
a cook's answer to the filmer's question) is deterministic.
"""

from __future__ import annotations

import logging
import re
from collections import Counter

from andaaz import lexicon
from andaaz.models import ModelClient, ModelError, ModelUnavailable
from andaaz.prompts import render
from andaaz.schemas import (
    CueType,
    LabelBatch,
    LabeledUtterance,
    Transcript,
    Utterance,
    UtteranceLabel,
)

log = logging.getLogger(__name__)

PAUSE_S = 0.7
MERGE_GAP_S = 3.0
SENTENCE_END = re.compile(r"[.?!।]$")
ANSWER_WINDOW_S = 12.0
INHERIT_WINDOW_S = 8.0


def split(transcript: Transcript) -> list[Utterance]:
    groups: list[list[int]] = []
    words = sorted(transcript.words, key=lambda w: w.start)
    for i, w in enumerate(words):
        if not groups:
            groups.append([i])
            continue
        prev = words[groups[-1][-1]]
        new = (
            w.start - prev.end > PAUSE_S
            or (w.speaker is not None and w.speaker != prev.speaker)
            or bool(SENTENCE_END.search(prev.text))
        )
        if new:
            groups.append([i])
        else:
            groups[-1].append(i)
    utterances = []
    for g in groups:
        ws = [words[i] for i in g]
        utterances.append(
            Utterance(
                id="",
                start=ws[0].start,
                end=ws[-1].end,
                text=" ".join(w.text for w in ws),
                speaker=ws[0].speaker,
            )
        )
    return _renumber(merge_unfinished(utterances))


def _clean_end(text: str) -> str:
    return re.sub(r"[\s,.;:!?।…-]+$", "", text)


def is_unfinished(text: str) -> bool:
    cleaned = _clean_end(text)
    if text.rstrip().endswith(("?", "।", "!")):
        return False
    m = lexicon.trigger_pattern("unfinished")
    return any(mm.end() == len(cleaned) for mm in m.finditer(cleaned))


def merge_unfinished(utterances: list[Utterance]) -> list[Utterance]:
    merged: list[Utterance] = []
    for u in utterances:
        if merged:
            prev = merged[-1]
            if (
                is_unfinished(prev.text)
                and u.start - prev.end <= MERGE_GAP_S
                and (u.speaker is None or u.speaker == prev.speaker)
            ):
                merged[-1] = prev.model_copy(update={"end": u.end, "text": f"{prev.text} {u.text}"})
                continue
        merged.append(u)
    return merged


def _renumber(utterances: list[Utterance]) -> list[Utterance]:
    return [u.model_copy(update={"id": f"u{i + 1:03d}"}) for i, u in enumerate(utterances)]


def cook_speaker(transcript: Transcript) -> str | None:
    counts = Counter(w.speaker for w in transcript.words if w.speaker)
    return counts.most_common(1)[0][0] if counts else None


def until_target(text: str) -> str | None:
    m = lexicon.trigger_pattern("until").search(text)
    if not m:
        return None
    after = text[m.end() :]
    after = _clean_end(after.split(",")[0].split("।")[0]).strip()
    tail = lexicon.trigger_pattern("until_tail")
    while True:
        cleaned = _clean_end(after).strip()
        found = [mm for mm in tail.finditer(cleaned) if mm.end() == len(cleaned)]
        if not found or found[-1].start() == 0:
            after = cleaned
            break
        after = cleaned[: found[-1].start()]
    if not after:
        before = _clean_end(text[: m.start()]).strip()
        return before or None
    return after


def duration_minutes(text: str) -> float | None:
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:minute|minutes|min|minat|मिनट)", text, re.IGNORECASE)
    if m:
        return float(m.group(1))
    words = lexicon.units()["numbers"]
    m = re.search(r"([\w\u0900-\u097F]+)\s*(?:minute|minutes|minat|मिनट)", text, re.IGNORECASE)
    if m and m.group(1).lower() in words:
        return float(words[m.group(1).lower()])
    if lexicon.boundary_pattern(["ghanta", "घंटा", "hour"]).search(text):
        return 60.0
    return None


def _is_question(text: str) -> bool:
    if text.rstrip().endswith("?"):
        return True
    first = text.strip().split(" ")[0] if text.strip() else ""
    return bool(first) and lexicon.has("question", first)


def regex_label(u: Utterance, cook: str | None) -> UtteranceLabel:
    text = u.text
    role = "filmer" if (u.speaker and cook and u.speaker != cook) else "cook"
    ingredient = lexicon.find_ingredient(text)
    amount = lexicon.parse_amount(text, ingredient)
    gesture = None
    if lexicon.has("technique", text):
        gesture = "technique"
    elif amount and amount.deictic:
        gesture = "quantity"
    common = {
        "id": u.id,
        "ingredient": ingredient,
        "vessel": lexicon.find_vessel(text),
        "phrase": amount.phrase if amount and gesture != "technique" else None,
        "gesture": gesture,
    }
    words = len(text.split())
    if _is_question(text):
        return UtteranceLabel(
            cue_type=CueType.QUESTION,
            speaker_role="filmer" if not cook or role == "filmer" else "cook",
            **common,
        )
    if lexicon.has("until", text):
        return UtteranceLabel(
            cue_type=CueType.UNTIL_STATE,
            target_state=until_target(text),
            speaker_role=role,
            **common,
        )
    if lexicon.has("confirm", text) and words <= 6:
        return UtteranceLabel(cue_type=CueType.CONFIRM, speaker_role=role, **common)
    if amount and gesture != "technique":
        return UtteranceLabel(cue_type=CueType.QUANTITY, speaker_role=role, **common)
    if lexicon.has("duration", text):
        return UtteranceLabel(
            cue_type=CueType.DURATION,
            duration_min=duration_minutes(text),
            speaker_role=role,
            **common,
        )
    if lexicon.has("action", text):
        return UtteranceLabel(cue_type=CueType.ACTION, speaker_role=role, **common)
    if lexicon.has("sensory", text):
        return UtteranceLabel(cue_type=CueType.SENSORY, speaker_role=role, **common)
    if lexicon.has("tip", text):
        return UtteranceLabel(cue_type=CueType.TIP, speaker_role=role, **common)
    return UtteranceLabel(cue_type=CueType.CHATTER, speaker_role=role, **common)


def _canonical(ingredient: str | None) -> str | None:
    if not ingredient:
        return None
    return lexicon.find_ingredient(ingredient) or ingredient.strip().lower()


def combine(llm: UtteranceLabel | None, rx: UtteranceLabel) -> UtteranceLabel:
    """LLM label first; the regex fills gaps and overrides a CHATTER that has a clear trigger."""
    if llm is None:
        return rx
    if llm.cue_type == CueType.CHATTER and rx.cue_type != CueType.CHATTER:
        return rx
    return llm.model_copy(
        update={
            "id": rx.id,
            "ingredient": _canonical(llm.ingredient) or rx.ingredient,
            "phrase": llm.phrase or rx.phrase,
            "vessel": llm.vessel or rx.vessel,
            "target_state": llm.target_state or rx.target_state,
            "duration_min": llm.duration_min or rx.duration_min,
            "gesture": llm.gesture or rx.gesture,
        }
    )


def link(labeled: list[LabeledUtterance]) -> list[LabeledUtterance]:
    """Deterministic links and inherited ingredients."""
    out = [lu.model_copy(deep=True) for lu in labeled]
    ids = {lu.id for lu in out}
    last_until: LabeledUtterance | None = None
    last_question: LabeledUtterance | None = None
    for i, lu in enumerate(out):
        lab = lu.label
        if lab.links_to and lab.links_to not in ids:
            lab.links_to = None
        if lab.cue_type == CueType.UNTIL_STATE:
            last_until = lu
        elif lab.cue_type == CueType.CONFIRM and lab.links_to is None and last_until is not None:
            lab.links_to = last_until.id
        if lab.cue_type == CueType.QUESTION:
            last_question = lu
        elif (
            last_question is not None
            and lab.speaker_role == "cook"
            and lab.links_to is None
            and lu.start - last_question.end <= ANSWER_WINDOW_S
        ):
            lab.links_to = last_question.id
            if lab.ingredient is None:
                lab.ingredient = last_question.label.ingredient
            last_question = None
        if lab.cue_type == CueType.QUANTITY and lab.ingredient is None:
            lab.ingredient = _nearest_ingredient(out, i)
    return out


def _nearest_ingredient(items: list[LabeledUtterance], i: int) -> str | None:
    here = items[i]
    best: tuple[float, str] | None = None
    for j, other in enumerate(items):
        if j == i or other.label.ingredient is None:
            continue
        if other.label.cue_type not in (CueType.QUANTITY, CueType.ACTION, CueType.QUESTION):
            continue
        gap = max(other.start - here.end, here.start - other.end, 0.0)
        if gap <= INHERIT_WINDOW_S and (best is None or gap < best[0]):
            best = (gap, other.label.ingredient)
    return best[1] if best else None


def label(
    utterances: list[Utterance], transcript: Transcript, model: ModelClient
) -> list[LabeledUtterance]:
    cook = cook_speaker(transcript)
    llm_labels: dict[str, UtteranceLabel] = {}
    if utterances:
        listing = "\n".join(
            f"{u.id} | {u.start:.1f} | {u.speaker or '?'} | {u.text}" for u in utterances
        )
        try:
            batch = model.structured("labels", render("utterances", utterances=listing), LabelBatch)
            llm_labels = {lab.id: lab for lab in batch.labels}
        except ModelUnavailable:
            log.info("No model for labels; using the regex labeller")
        except ModelError as exc:
            log.warning("Label call failed, using the regex labeller: %s", exc)
    labeled = [
        LabeledUtterance(
            **u.model_dump(), label=combine(llm_labels.get(u.id), regex_label(u, cook))
        )
        for u in utterances
    ]
    return link(labeled)
