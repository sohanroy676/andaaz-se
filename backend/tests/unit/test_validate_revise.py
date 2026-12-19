import pytest

from andaaz.pipeline.revise import AnswerError, apply_answers
from andaaz.pipeline.validate import MAX_QUESTIONS, pending_questions, validate
from andaaz.schemas import (
    Answer,
    Ingredient,
    MinutesRange,
    OpenCondition,
    Provenance,
    Quantity,
    Recipe,
    RecipeStep,
    Step,
    Timeline,
)


def ing(
    name: str, conf: float, lo: float = 10, hi: float = 20, unit: str = "ml", steps=(1,)
) -> Ingredient:  # type: ignore[no-untyped-def]
    return Ingredient(
        name=name,
        qty=Quantity(min=lo, max=hi, unit=unit),
        said=f"thoda sa {name}.",
        provenance=Provenance.INFERRED,
        evidence_ts=[5.0],
        confidence=conf,
        step_ns=list(steps),
    )


def recipe_with(*ings: Ingredient, steps: list[RecipeStep] | None = None) -> Recipe:
    return Recipe(
        id="r1",
        title="t",
        video_duration=100,
        ingredients=list(ings),
        steps=steps or [RecipeStep(n=1, text="Add.", start=0, end=100, evidence_ts=[5])],
    )


def timeline(conditions: list[OpenCondition] | None = None) -> Timeline:
    return Timeline(duration=100, steps=[Step(n=1, start=0, end=100, conditions=conditions or [])])


def test_low_confidence_becomes_a_question_and_high_does_not() -> None:
    r = validate(recipe_with(ing("ghee", 0.45), ing("carrot", 0.8)), timeline(), [])
    assert [q.target for q in r.questions] == ["ghee"]
    assert 'said "thoda sa ghee"' in r.questions[0].text


def test_at_most_six_questions_ranked_by_impact() -> None:
    names = ["sugar", "ghee", "salt", "milk", "khoya", "carrot", "cardamom", "pistachios"]
    r = validate(recipe_with(*(ing(n, 0.3) for n in names)), timeline(), [])
    assert len(r.questions) == MAX_QUESTIONS
    assert r.questions[0].target == "sugar"
    assert "pistachios" not in {q.target for q in r.questions}
    assert any("pistachios" in w for w in r.warnings)


def test_until_without_seen_done_frame_is_asked() -> None:
    cond = OpenCondition(
        utterance_id="u2", target_state="darker", start=5, end=80, closed_by="next_action"
    )
    r = validate(recipe_with(), timeline([cond]), [])
    assert [q.kind for q in r.questions] == ["until"]


def test_duration_mismatch_is_asked() -> None:
    step = RecipeStep(
        n=1,
        text="x",
        start=0,
        end=100,
        minutes=MinutesRange(min=1, max=2),
        said_minutes=10,
        evidence_ts=[1],
    )
    r = validate(recipe_with(steps=[step]), timeline(), [])
    assert [q.kind for q in r.questions] == ["duration"]


def test_repair_clamps_times_and_attaches_orphan_ingredients() -> None:
    step = RecipeStep(n=1, text="x", start=0, end=150, done_ts=140, evidence_ts=[])
    orphan = ing("ghee", 0.9, steps=())
    r = validate(recipe_with(orphan, steps=[step]), timeline(), [])
    assert r.steps[0].end == 100 and r.steps[0].done_ts == 100
    assert r.steps[0].inferred
    assert r.ingredients[0].step_ns == [1]


def test_safety_notes_and_eval_counts() -> None:
    r = validate(recipe_with(ing("ghee", 0.9), ing("milk", 0.9)), timeline(), [])
    assert len(r.safety) == 2 and r.eval == {"confirmed": 0, "total": 2}


def asked() -> Recipe:
    return validate(recipe_with(ing("ghee", 0.45)), timeline(), [])


def test_answer_right_confirms_and_clears_the_question() -> None:
    r = apply_answers(asked(), [Answer(question_id="qty-ghee", choice="right")])
    r = validate(r, timeline(), [])
    g = r.ingredients[0]
    assert g.provenance == Provenance.USER and g.user_confirmed and g.confidence == 1.0
    assert pending_questions(r) == [] and r.eval["confirmed"] == 1


def test_answer_less_and_more_shift_the_range() -> None:
    less = apply_answers(asked(), [Answer(question_id="qty-ghee", choice="less")]).ingredients[0]
    more = apply_answers(asked(), [Answer(question_id="qty-ghee", choice="more")]).ingredients[0]
    assert less.qty.max == 10 and less.qty.min < 10
    assert more.qty.min == 20 and more.qty.max == 30


def test_answer_with_text_is_parsed() -> None:
    r = apply_answers(asked(), [Answer(question_id="qty-ghee", choice="value", text="do chammach")])
    assert r.ingredients[0].qty.min == 20 and r.questions[0].answer == "do chammach"
    with pytest.raises(AnswerError):
        apply_answers(asked(), [Answer(question_id="qty-ghee", choice="value", text="pata nahi")])


def test_dont_know_keeps_the_range_and_adds_a_note() -> None:
    r = apply_answers(asked(), [Answer(question_id="qty-ghee", choice="dont_know")])
    g = r.ingredients[0]
    assert (g.qty.min, g.qty.max) == (10, 20) and not g.user_confirmed and g.notes
    assert pending_questions(validate(r, timeline(), [])) == []


def test_bad_answers_are_rejected() -> None:
    with pytest.raises(AnswerError):
        apply_answers(asked(), [Answer(question_id="nope", choice="right")])
    cond = OpenCondition(
        utterance_id="u2", target_state="darker", start=5, end=80, closed_by="next_action"
    )
    r = validate(recipe_with(), timeline([cond]), [])
    with pytest.raises(AnswerError):
        apply_answers(r, [Answer(question_id=r.questions[0].id, choice="more")])
