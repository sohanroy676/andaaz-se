import pytest
from helpers import FakeModel, lu, media

from andaaz.models import ModelError
from andaaz.pipeline import agent
from andaaz.pipeline.timeline import build_timeline
from andaaz.pipeline.windows import build_windows
from andaaz.schemas import (
    CueType as C,
)
from andaaz.schemas import (
    JobMeta,
    Provenance,
    RecipeText,
    StepText,
    StepVision,
    VisionObservation,
)


def build(items, vision=None, duration=300.0):  # type: ignore[no-untyped-def]
    m = media(duration)
    tl = build_timeline(items, m)
    ws = build_windows(items, tl, m)
    recipe = agent.assemble(
        "job1",
        items,
        tl,
        ws,
        vision or [],
        JobMeta(dish="Halwa"),
        model_name="fake",
        languages=["hi-IN"],
    )
    return recipe, tl, ws


def seen(
    uid: str, lo: float, hi: float, unit: str, conf: float, visible: bool = True
) -> StepVision:
    return StepVision(
        step_n=1,
        model="fake",
        observations=[
            VisionObservation(
                utterance_id=uid,
                visible=visible,
                amount_min=lo,
                amount_max=hi,
                unit=unit,
                confidence=conf,
            )
        ],
    )


def test_every_quantity_has_range_provenance_evidence_confidence() -> None:
    items = [
        lu("u1", 10, "thoda sa ghee daalo", C.QUANTITY, ingredient="ghee", phrase="thoda sa"),
        lu("u2", 40, "gajar daalo", C.ACTION, ingredient="carrot"),
    ]
    recipe, *_ = build(items)
    for ing in recipe.ingredients:
        assert ing.qty.min <= ing.qty.max
        assert ing.provenance in Provenance
        assert ing.evidence_ts and 0 <= ing.confidence <= 1


def test_clear_vision_beats_a_stated_amount() -> None:
    items = [lu("u1", 10, "do chammach ghee daalo", C.QUANTITY, ingredient="ghee")]
    recipe, *_ = build(items, [seen("u1", 30, 40, "ml", 0.8)])
    (ghee,) = recipe.ingredients
    assert ghee.provenance == Provenance.SEEN and (ghee.qty.min, ghee.qty.max) == (30, 40)


def test_stated_amount_beats_weak_vision_and_lexicon() -> None:
    items = [lu("u1", 10, "do chammach ghee daalo", C.QUANTITY, ingredient="ghee")]
    recipe, *_ = build(items, [seen("u1", 25, 35, "ml", 0.5)])
    (ghee,) = recipe.ingredients
    assert ghee.provenance == Provenance.SAID and ghee.qty.unit == "ml"


def test_weak_vision_beats_a_pointed_itna() -> None:
    items = [lu("u1", 10, "bas itna ghee", C.QUANTITY, ingredient="ghee", gesture="quantity")]
    recipe, *_ = build(items, [seen("u1", 30, 45, "ml", 0.55)])
    (ghee,) = recipe.ingredients
    assert ghee.provenance == Provenance.SEEN and ghee.confidence == 0.55


def test_sources_more_than_2x_apart_lower_confidence() -> None:
    items = [lu("u1", 10, "ek chammach ghee daalo", C.QUANTITY, ingredient="ghee")]
    recipe, *_ = build(items, [seen("u1", 60, 80, "ml", 0.9)])
    (ghee,) = recipe.ingredients
    assert ghee.confidence <= 0.5 and any("disagree" in n for n in ghee.notes)


def test_invisible_pan_never_counts_as_seen() -> None:
    items = [lu("u1", 10, "itna ghee daalo", C.QUANTITY, ingredient="ghee")]
    recipe, *_ = build(items, [seen("u1", 30, 45, "ml", 0.9, visible=False)])
    assert recipe.ingredients[0].provenance == Provenance.INFERRED


def test_repeated_additions_are_summed_with_per_step_amounts() -> None:
    items = [
        lu("u1", 10, "ek katori cheeni daalo", C.QUANTITY, ingredient="sugar"),
        lu("u2", 100, "aur aadhi katori cheeni daalo", C.QUANTITY, ingredient="sugar"),
    ]
    recipe, *_ = build(items)
    (sugar,) = recipe.ingredients
    assert sugar.qty.min == 225 and sugar.qty.max == 300
    assert set(sugar.per_step) == {1, 2} and len(sugar.step_ns) == 2


def test_ingredient_without_any_amount_is_a_low_confidence_inference() -> None:
    items = [lu("u1", 10, "gajar daalo", C.ACTION, ingredient="carrot")]
    recipe, *_ = build(items)
    (carrot,) = recipe.ingredients
    assert carrot.provenance == Provenance.INFERRED and carrot.confidence == 0.3


def test_filmer_question_is_not_an_addition() -> None:
    items = [
        lu("u1", 10, "ghee daalo", C.ACTION, ingredient="ghee"),
        lu(
            "u2",
            14,
            "kitna ghee?",
            C.QUESTION,
            ingredient="ghee",
            speaker="spk_1",
            speaker_role="filmer",
        ),
    ]
    recipe, *_ = build(items)
    assert len(recipe.ingredients) == 1 and recipe.ingredients[0].step_ns == [1]


def test_steps_have_done_time_from_vision_or_condition() -> None:
    items = [
        lu("u1", 0, "gajar daalo", C.ACTION, ingredient="carrot"),
        lu("u2", 5, "jab tak gehra na ho", C.UNTIL_STATE, target_state="darker"),
        lu("u3", 200, "doodh daalo", C.ACTION, ingredient="milk"),
    ]
    vision = [
        StepVision(
            step_n=1,
            model="fake",
            observations=[
                VisionObservation(
                    utterance_id="u2", visible=True, state_holds_at=150, confidence=0.8
                )
            ],
        )
    ]
    recipe, *_ = build(items, vision)
    assert recipe.steps[0].done_ts == 150
    assert recipe.steps[0].minutes is not None and recipe.steps[0].look_for[0] == "darker"
    no_vision, *_ = build(items)
    assert no_vision.steps[0].done_ts == 200


def test_writer_text_is_used_but_amounts_in_prose_are_rejected() -> None:
    items = [lu("u1", 10, "thoda sa ghee daalo", C.QUANTITY, ingredient="ghee")]
    recipe, tl, ws = build(items)
    reply = RecipeText(
        title="Gajar ka halwa",
        steps=[StepText(n=1, text="Add 2 tbsp ghee.", text_hi="घी डालें।", look_for=["shiny"])],
        names_hi={"ghee": "घी"},
    )
    out = agent.write_text(recipe, items, tl, ws, FakeModel({"recipe": reply}), "Halwa")
    assert out.steps[0].text == recipe.steps[0].text
    assert out.steps[0].text_hi == "घी डालें।" and "shiny" in out.steps[0].look_for
    assert out.title == "Halwa"


@pytest.mark.parametrize("error", [ModelError("down")])
def test_writer_failure_keeps_template_text(error: Exception) -> None:
    items = [lu("u1", 10, "ghee daalo", C.ACTION, ingredient="ghee")]
    recipe, tl, ws = build(items)
    out = agent.write_text(recipe, items, tl, ws, FakeModel({"recipe": error}), None)
    assert out == recipe
