"""Lexicons (units, ingredients, triggers, safety) and the deterministic lookups on them.

All text matching is script-aware: Hindi arrives in Devanagari and English in Roman script,
and Devanagari vowel signs are not `\\w` in Python, so word boundaries are spelled out.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

import yaml

from andaaz.schemas import Provenance, Quantity

_DIR = Path(__file__).parent
_WORD = r"[\w\u0900-\u097F]"


def boundary_pattern(alternatives: list[str], *, regex: bool = False) -> re.Pattern[str]:
    """Compile alternatives into one pattern that only matches whole words."""
    parts = alternatives if regex else [re.escape(a) for a in alternatives]
    parts = sorted(parts, key=len, reverse=True)
    return re.compile(rf"(?<!{_WORD})(?:{'|'.join(parts)})(?!{_WORD})", re.IGNORECASE)


@cache
def _load(name: str) -> dict[str, Any]:
    with (_DIR / name).open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    assert isinstance(data, dict)
    return data


def units() -> dict[str, Any]:
    return _load("units.yaml")


def ingredients() -> dict[str, Any]:
    return _load("ingredients.yaml")


def triggers() -> dict[str, Any]:
    return _load("triggers.yaml")


def safety() -> dict[str, Any]:
    return _load("safety.yaml")


@cache
def trigger_pattern(key: str) -> re.Pattern[str]:
    return boundary_pattern([str(x) for x in triggers()[key]], regex=True)


def has(key: str, text: str) -> bool:
    return trigger_pattern(key).search(text) is not None


@cache
def _ingredient_pattern() -> tuple[re.Pattern[str], dict[str, str]]:
    alias_to_name: dict[str, str] = {}
    for name, info in ingredients().items():
        for alias in [name, *info.get("aliases", [])]:
            alias_to_name[str(alias).lower()] = name
    return boundary_pattern(list(alias_to_name)), alias_to_name


def find_ingredients(text: str) -> list[tuple[str, int]]:
    """All ingredients mentioned in `text`, as (canonical name, character offset)."""
    pattern, alias_to_name = _ingredient_pattern()
    return [(alias_to_name[m.group(0).lower()], m.start()) for m in pattern.finditer(text)]


def find_ingredient(text: str) -> str | None:
    found = find_ingredients(text)
    return found[0][0] if found else None


def ingredient_info(name: str | None) -> dict[str, Any]:
    if name and name in ingredients():
        info = ingredients()[name]
        assert isinstance(info, dict)
        return info
    return {"hi": None, "category": "other", "impact": 0.3, "scales": True}


def find_vessel(text: str) -> str | None:
    for vessel, aliases in triggers()["vessels"].items():
        if boundary_pattern([str(a) for a in aliases]).search(text):
            return str(vessel)
    return None


def verb_en(text: str) -> str | None:
    verbs: dict[str, str] = triggers()["verbs_en"]
    best: tuple[int, str] | None = None
    for verb, english in verbs.items():
        m = re.search(rf"(?<!{_WORD}){re.escape(verb)}", text, re.IGNORECASE)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), english)
    return best[1] if best else None


# ---------- amounts ----------


@dataclass(frozen=True)
class AmountParse:
    qty: Quantity
    phrase: str
    provenance: Provenance
    confidence: float
    deictic: bool


@cache
def _number_pattern() -> re.Pattern[str]:
    words = [str(w) for w in units()["numbers"]]
    alt = "|".join(
        [r"\d+(?:\.\d+)?", *sorted((re.escape(w) for w in words), key=len, reverse=True)]
    )
    return re.compile(rf"(?<!{_WORD})({alt})(?!{_WORD})", re.IGNORECASE)


@cache
def _unit_aliases() -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for name, info in units()["units"].items():
        for alias in [name, *info.get("aliases", [])]:
            pairs.append((str(alias).lower(), str(name)))
    return sorted(pairs, key=lambda p: len(p[0]), reverse=True)


def _number_value(token: str) -> float:
    try:
        return float(token)
    except ValueError:
        return float(units()["numbers"][token.lower()])


def _explicit(text: str, katori_ml: float | None) -> AmountParse | None:
    """`do chammach`, `500 gram`, `aadha kilo`, `ek katori`, or a bare unit like `katori`."""
    lowered = text.lower()
    unit_alt = "|".join(re.escape(a) for a, _ in _unit_aliases())
    num_alt = _number_pattern().pattern
    m = re.search(rf"(?:{num_alt}\s*)?(?<!{_WORD})({unit_alt})(?!{_WORD})", lowered)
    if not m:
        return None
    alias = m.group(2)
    unit_name = dict(_unit_aliases())[alias]
    info = units()["units"][unit_name]
    count = _number_value(m.group(1)) if m.group(1) else 1.0
    lo, hi = float(info["min"]), float(info["max"])
    if info.get("user_scaled") and katori_ml:
        lo = hi = float(katori_ml)
    qty = _normalise(
        Quantity(min=round(lo * count, 2), max=round(hi * count, 2), unit=info["unit"])
    )
    exact = lo == hi
    return AmountParse(qty, m.group(0).strip(), Provenance.SAID, 0.8 if exact else 0.7, False)


def _normalise(q: Quantity) -> Quantity:
    if q.unit == "g" and q.min >= 1000:
        return Quantity(min=q.min / 1000, max=q.max / 1000, unit="kg")
    if q.unit == "ml" and q.min >= 1000:
        return Quantity(min=q.min / 1000, max=q.max / 1000, unit="l")
    return q


def _vague(text: str, ingredient: str | None) -> AmountParse | None:
    for name, info in units()["vague"].items():
        m = boundary_pattern([str(a) for a in [name, *info["aliases"]]]).search(text)
        if not m:
            continue
        category = ingredient_info(ingredient)["category"]
        base = units()["category_ranges"].get(category, units()["category_ranges"]["other"])
        scale = float(info.get("scale", 1.0))
        deictic = bool(info.get("deictic"))
        if deictic:
            # A pointed-at amount could be anywhere from half to double a "thoda sa".
            lo, hi = base["min"] * 0.5, base["max"] * 2
        else:
            lo, hi = base["min"] * scale, base["max"] * scale
        qty = Quantity(min=round(lo, 2), max=round(hi, 2), unit=base["unit"])
        return AmountParse(qty, m.group(0), Provenance.INFERRED, float(info["confidence"]), deictic)
    return None


def parse_amount(
    text: str, ingredient: str | None = None, katori_ml: float | None = None
) -> AmountParse | None:
    """An explicit amount wins over a vague phrase; numbers next to an ingredient are pieces."""
    explicit = _explicit(text, katori_ml)
    if explicit:
        return explicit
    vague = _vague(text, ingredient)
    if vague:
        return vague
    if ingredient:
        # Only a number right before the ingredient counts ("4 elaichi"); "daal do" is a verb.
        pattern, _ = _ingredient_pattern()
        m = re.search(rf"{_number_pattern().pattern}\s*(?:{pattern.pattern})", text, re.IGNORECASE)
        if m:
            n = _number_value(m.group(1))
            return AmountParse(
                Quantity(min=n, max=n, unit="piece"), m.group(0), Provenance.SAID, 0.7, False
            )
    return None


def default_amount(ingredient: str | None) -> AmountParse:
    """Nothing said or seen: the category range, flagged as a low-confidence inference."""
    category = ingredient_info(ingredient)["category"]
    base = units()["category_ranges"].get(category, units()["category_ranges"]["other"])
    qty = Quantity(min=base["min"], max=base["max"], unit=base["unit"])
    return AmountParse(qty, "", Provenance.INFERRED, 0.3, False)


def units_lexicon(
    phrase: str, ingredient: str | None = None, katori_ml: float | None = None
) -> dict[str, Any]:
    """Tool for the recipe agent: a household phrase to an honest range."""
    parsed = parse_amount(phrase, ingredient, katori_ml) or default_amount(ingredient)
    return {
        "min": parsed.qty.min,
        "max": parsed.qty.max,
        "unit": parsed.qty.unit,
        "provenance": parsed.provenance.value,
        "confidence": parsed.confidence,
        "deictic": parsed.deictic,
    }


def safety_notes(texts: list[str]) -> list[str]:
    joined = " ".join(texts)
    notes = []
    for rule in safety().values():
        if boundary_pattern([str(t) for t in rule["triggers"]]).search(joined):
            notes.append(str(rule["note"]))
    return notes


def to_base(q: Quantity) -> tuple[float, float, str]:
    """(min, max, base unit) so amounts in ml, tsp, tbsp, cup or l can be compared and summed."""
    table: dict[str, Any] = units()["to_base"]
    info = table.get(q.unit)
    if info is None:
        return q.min, q.max, q.unit
    f = float(info["factor"])
    return q.min * f, q.max * f, str(info["base"])


def from_base(lo: float, hi: float, base: str) -> Quantity:
    """Pick a readable unit for a base amount (ml under 15 stays ml, 1000+ becomes l or kg)."""
    if base == "ml" and lo >= 1000:
        return Quantity(min=round(lo / 1000, 2), max=round(hi / 1000, 2), unit="l")
    if base == "g" and lo >= 1000:
        return Quantity(min=round(lo / 1000, 2), max=round(hi / 1000, 2), unit="kg")
    return Quantity(min=round(lo, 2), max=round(hi, 2), unit=base)


def ratio(a: Quantity, b: Quantity) -> float | None:
    """How far apart two amounts are (midpoint ratio, >= 1), or None if units cannot compare."""
    a0, a1, au = to_base(a)
    b0, b1, bu = to_base(b)
    if au != bu:
        return None
    am, bm = (a0 + a1) / 2, (b0 + b1) / 2
    if am <= 0 or bm <= 0:
        return None
    return max(am / bm, bm / am)


def heat_of(text: str) -> str | None:
    for level, words in triggers()["heat"].items():
        if boundary_pattern([str(w) for w in words]).search(text):
            return str(level)
    return None
