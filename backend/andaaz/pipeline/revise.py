"""Ask Dadi: apply answers to the recipe. Dadi's answer beats every other source.

Deterministic, so an answer updates the card instantly; the validator then re-runs.
"""

from __future__ import annotations

from andaaz import lexicon
from andaaz.schemas import Answer, MinutesRange, Provenance, Quantity, Recipe

LESS = (0.6, 1.0)  # "less": from 60% of the low end up to the low end
MORE = (1.0, 1.5)  # "more": from the high end up to 150% of it


class AnswerError(ValueError):
    pass


def _scale(q: Quantity, lo_f: float, hi_f: float, *, low_base: bool) -> Quantity:
    base = q.min if low_base else q.max
    return Quantity(min=round(base * lo_f, 2), max=round(base * hi_f, 2), unit=q.unit)


def apply_answers(recipe: Recipe, answers: list[Answer]) -> Recipe:
    r = recipe.model_copy(deep=True)
    questions = {q.id: q for q in r.questions}
    for a in answers:
        q = questions.get(a.question_id)
        if q is None:
            raise AnswerError(f"unknown question {a.question_id}")
        if a.choice not in q.options and a.choice != "value":
            raise AnswerError(f"{a.choice} is not an option for {q.id}")
        if q.kind == "quantity":
            _answer_quantity(r, q.target, a)
        elif q.kind == "until":
            _answer_until(r, q.target, a)
        elif q.kind == "duration":
            _answer_duration(r, q.target, a)
        q.answer = a.text.strip() if a.choice == "value" and a.text else a.choice
    return r


def _answer_quantity(r: Recipe, name: str, a: Answer) -> None:
    ing = next((i for i in r.ingredients if i.name == name), None)
    if ing is None:
        raise AnswerError(f"unknown ingredient {name}")
    old = ing.qty
    new: Quantity | None = None
    if a.choice == "right":
        new = old
    elif a.choice == "less":
        new = _scale(old, *LESS, low_base=True)
    elif a.choice == "more":
        new = _scale(old, *MORE, low_base=False)
    elif a.choice == "value":
        if a.value is not None:
            new = a.value
        elif a.text:
            parsed = lexicon.parse_amount(a.text, name, r.utensil_ml)
            if parsed is None:
                raise AnswerError(f"could not read an amount from {a.text!r}")
            new = parsed.qty
        else:
            raise AnswerError("a value answer needs `value` or `text`")
    if new is None:  # dont_know
        ing.notes.append("Dadi wasn't sure either; start with the low end and taste.")
        return
    if ing.per_step and old.max > 0:
        f_lo, f_hi = new.min / old.min if old.min else 1.0, new.max / old.max
        ing.per_step = {
            n: Quantity(min=round(q.min * f_lo, 2), max=round(q.max * f_hi, 2), unit=q.unit)
            for n, q in ing.per_step.items()
        }
    ing.qty = new
    ing.provenance = Provenance.USER
    ing.confidence = 1.0 if a.choice in ("right", "value") else 0.85
    ing.user_confirmed = True
    if a.text:
        ing.notes.append(f'Dadi: "{a.text.strip()}"')


def _answer_until(r: Recipe, target: str, a: Answer) -> None:
    step = next((s for s in r.steps if str(s.n) == target), None)
    if step is None:
        raise AnswerError(f"unknown step {target}")
    if a.choice == "right":
        step.user_confirmed = True
        step.notes.append("Dadi confirmed this is the done look.")
    else:
        step.notes.append("Done look not confirmed; go by smell and texture too.")


def _answer_duration(r: Recipe, target: str, a: Answer) -> None:
    step = next((s for s in r.steps if str(s.n) == target), None)
    if step is None or step.minutes is None:
        raise AnswerError(f"step {target} has no time to answer about")
    m = step.minutes
    if a.choice == "right":
        step.user_confirmed = True
    elif a.choice == "less" and step.said_minutes:
        step.minutes = MinutesRange(min=step.said_minutes * 0.8, max=step.said_minutes * 1.2)
    elif a.choice == "more":
        step.minutes = MinutesRange(min=m.max, max=round(m.max * 1.3, 1))
    elif a.choice == "value" and a.value is not None and a.value.unit.startswith("min"):
        step.minutes = MinutesRange(min=a.value.min, max=a.value.max)
