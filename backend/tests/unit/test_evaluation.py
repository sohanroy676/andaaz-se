from pathlib import Path

from helpers import FakeModel

from andaaz import evaluation as ev
from andaaz.schemas import (
    Ingredient,
    Provenance,
    Quantity,
    Question,
    Recipe,
    RecipeStep,
    Transcript,
    Word,
)


def recipe() -> Recipe:
    ghee = Ingredient(
        name="ghee",
        qty=Quantity(min=30, max=45, unit="ml"),
        provenance=Provenance.SEEN,
        evidence_ts=[252.0],
        confidence=0.8,
        step_ns=[1],
    )
    sugar = Ingredient(
        name="sugar",
        qty=Quantity(min=150, max=200, unit="g"),
        provenance=Provenance.USER,
        evidence_ts=[300.0],
        confidence=1,
        step_ns=[2],
        user_confirmed=True,
    )
    return Recipe(
        id="r1",
        title="Halwa",
        ingredients=[ghee, sugar],
        steps=[
            RecipeStep(n=1, text="x", start=0, end=10, done_ts=8),
            RecipeStep(n=2, text="y", start=10, end=20),
        ],
        questions=[Question(id="q", kind="quantity", target="ghee", text="?", answer="right")],
    )


def test_compare_shows_missing_evidence_in_the_baseline() -> None:
    base = ev.BaselineRecipe(
        ingredients=[
            ev.BaselineIngredient(name="Ghee", amount="2 tbsp"),
            ev.BaselineIngredient(name="Kesar", amount="pinch"),
        ]
    )
    report = ev.compare(recipe(), base)
    assert "| ghee | 2 tbsp | 30-45 ml (seen) | 04:12 |" in report
    assert "| sugar | (missing)" in report and "Only in the baseline: Kesar" in report


def test_baseline_uses_one_prompt_and_degrades_offline(tmp_path: Path) -> None:
    tx = Transcript(words=[Word(text="ghee", start=0, end=1)])
    model = FakeModel(
        {"baseline": {"title": "Halwa", "ingredients": [{"name": "ghee", "amount": "2 tbsp"}]}}
    )
    assert ev.run_baseline(tx, model).ingredients[0].amount == "2 tbsp"
    assert model.calls == [("baseline", 0)]
    assert "needs a model" in ev.run_baseline(tx, FakeModel()).title


def test_score_counts_only_judged_items(tmp_path: Path) -> None:
    labels = tmp_path / "l.yaml"
    labels.write_text(
        "quantities: {ghee: confirmed, sugar: wrong}\ndone_frames: {1: correct, 2: unsure}\n"
    )
    s = ev.score(recipe(), ev.load_labels(labels))
    assert s["quantities_confirmed_pct"] == 50.0 and s["done_frames_correct_pct"] == 100.0
    assert s["done_frames_judged"] == 1 and s["answered_by_cook"] == 1
    assert ev.score(recipe(), ev.Labels())["quantities_confirmed_pct"] == 0.0
