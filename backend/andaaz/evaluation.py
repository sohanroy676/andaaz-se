"""Mini-eval and the one-shot baseline (design section 9).

- `run_baseline`: the same transcript (and the video, if small enough) through ONE prompt,
  "write the recipe". This is what existing tools do.
- `compare`: side by side, for each ingredient, the baseline's amount text against our
  range, provenance and evidence timestamp.
- `score`: real numbers from a labels file filled in by a person who checked the result
  with the cook: % of quantities the cook confirmed, % of "until" done-frames judged right,
  questions asked. Report the numbers as measured, even when modest.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field

from andaaz import lexicon
from andaaz.models import Media, ModelClient, ModelError, ModelUnavailable
from andaaz.pipeline.validate import fmt_ts
from andaaz.prompts import render
from andaaz.schemas import Recipe, Transcript

MAX_BASELINE_VIDEO_BYTES = 20 * 1024 * 1024


class BaselineIngredient(BaseModel):
    name: str
    amount: str = ""


class BaselineRecipe(BaseModel):
    title: str = ""
    ingredients: list[BaselineIngredient] = Field(default_factory=list)
    steps: list[str] = Field(default_factory=list)


class Labels(BaseModel):
    """Filled in by hand after showing the result to the cook."""

    quantities: dict[str, Literal["confirmed", "wrong", "unsure"]] = Field(default_factory=dict)
    done_frames: dict[int, Literal["correct", "wrong", "unsure"]] = Field(default_factory=dict)


def run_baseline(
    transcript: Transcript, model: ModelClient, video: Path | None = None
) -> BaselineRecipe:
    text = " ".join(w.text for w in transcript.words)
    media: list[Media] = []
    if video is not None and video.is_file() and video.stat().st_size <= MAX_BASELINE_VIDEO_BYTES:
        media.append(Media(data=video.read_bytes(), kind="video", fmt="mp4"))
    prompt = render("baseline", transcript=f"Transcript:\n{text}")
    try:
        return model.structured("baseline", prompt, BaselineRecipe, media)
    except (ModelUnavailable, ModelError):
        return BaselineRecipe(title="(baseline needs a model: set MODEL=gemini or nova)")


def compare(recipe: Recipe, baseline: BaselineRecipe) -> str:
    rows = ["| Ingredient | One-shot LLM | Andaaz Se | Evidence |", "|---|---|---|---|"]
    by_name = {(lexicon.find_ingredient(b.name) or b.name.lower()): b for b in baseline.ingredients}
    for ing in recipe.ingredients:
        b = by_name.get(ing.name)
        q = ing.qty
        ours = (
            f"{q.min:g}-{q.max:g} {q.unit} ({ing.provenance.value})"
            if q.min != q.max
            else (f"{q.min:g} {q.unit} ({ing.provenance.value})")
        )
        ev = ", ".join(fmt_ts(t) for t in ing.evidence_ts[:2]) or "-"
        rows.append(
            f"| {ing.name} | {b.amount if b and b.amount else '(missing)'} | {ours} | {ev} |"
        )
    missing = [b.name for k, b in by_name.items() if k not in {i.name for i in recipe.ingredients}]
    lines = [f"# Baseline vs Andaaz Se: {recipe.title}", "", *rows, ""]
    if missing:
        lines.append(f"Only in the baseline: {', '.join(missing)}")
    with_evidence = sum(1 for i in recipe.ingredients if i.evidence_ts)
    lines += [
        "",
        "- Andaaz Se amounts with a range and a video timestamp: "
        f"{with_evidence}/{len(recipe.ingredients)}",
        "- One-shot amounts with evidence: 0 (the baseline gives no timestamps or provenance)",
        f"- Steps: baseline {len(baseline.steps)}, Andaaz Se {len(recipe.steps)} "
        f"({sum(1 for s in recipe.steps if s.done_thumb)} with a Start/Done picture pair)",
    ]
    return "\n".join(lines)


def load_labels(path: Path) -> Labels:
    return Labels.model_validate(yaml.safe_load(path.read_text("utf-8")) or {})


def score(recipe: Recipe, labels: Labels) -> dict[str, float | int]:
    q_judged = [v for v in labels.quantities.values() if v != "unsure"]
    f_judged = [v for v in labels.done_frames.values() if v != "unsure"]
    return {
        "quantities_total": len(recipe.ingredients),
        "quantities_judged": len(q_judged),
        "quantities_confirmed_pct": round(100 * q_judged.count("confirmed") / len(q_judged), 1)
        if q_judged
        else 0.0,
        "until_steps": sum(1 for s in recipe.steps if s.done_ts is not None),
        "done_frames_judged": len(f_judged),
        "done_frames_correct_pct": round(100 * f_judged.count("correct") / len(f_judged), 1)
        if f_judged
        else 0.0,
        "questions_asked": len(recipe.questions),
        "answered_by_cook": sum(1 for q in recipe.questions if q.answer is not None),
    }


def score_report(recipe: Recipe, labels: Labels) -> str:
    s = score(recipe, labels)
    return "\n".join(
        [
            f"# Mini-eval: {recipe.title}",
            "",
            f"- Quantities confirmed by the cook: {s['quantities_confirmed_pct']}% "
            f"({s['quantities_judged']} judged of {s['quantities_total']})",
            f"- Until done-frames judged correct: {s['done_frames_correct_pct']}% "
            f"({s['done_frames_judged']} judged of {s['until_steps']})",
            f"- Ask Dadi questions: {s['questions_asked']} ({s['answered_by_cook']} answered)",
        ]
    )
