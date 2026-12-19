import pytest

from andaaz import lexicon
from andaaz.schemas import Provenance, Quantity


def test_explicit_spoons_are_said_with_a_range() -> None:
    p = lexicon.parse_amount("do chammach ghee daalo", "ghee")
    assert p is not None
    assert (p.qty.min, p.qty.max, p.qty.unit) == (20, 30, "ml")
    assert p.provenance == Provenance.SAID


def test_devanagari_amount_and_ingredient() -> None:
    assert lexicon.find_ingredient("अब दो चम्मच घी डालो") == "ghee"
    p = lexicon.parse_amount("अब दो चम्मच घी डालो", "ghee")
    assert p is not None and p.qty.unit == "ml" and p.qty.min == 20


def test_kilos_normalise_to_kg_and_half_stays_in_grams() -> None:
    half = lexicon.parse_amount("aadha kilo gajar", "carrot")
    two = lexicon.parse_amount("do kilo gajar", "carrot")
    assert half is not None and two is not None
    assert (half.qty.min, half.qty.unit) == (500, "g")
    assert (two.qty.min, two.qty.unit) == (2, "kg")


def test_katori_uses_the_users_katori_size() -> None:
    p = lexicon.parse_amount("ek katori cheeni", "sugar", katori_ml=120)
    assert p is not None
    assert (p.qty.min, p.qty.max) == (120, 120)


def test_vague_amount_uses_the_ingredient_category() -> None:
    ghee = lexicon.parse_amount("thoda sa ghee", "ghee")
    salt = lexicon.parse_amount("thoda sa namak", "salt")
    assert ghee is not None and salt is not None
    assert ghee.qty.unit == "ml" and salt.qty.unit == "tsp"
    assert ghee.provenance == Provenance.INFERRED and ghee.confidence < 0.6


def test_deictic_itna_is_wider_and_flagged() -> None:
    itna = lexicon.parse_amount("bas itna", "ghee")
    thoda = lexicon.parse_amount("thoda sa", "ghee")
    assert itna is not None and thoda is not None
    assert itna.deictic and not thoda.deictic
    assert itna.qty.max > thoda.qty.max and itna.qty.min < thoda.qty.min


def test_daal_do_is_a_verb_not_two_pieces() -> None:
    assert lexicon.parse_amount("ghee daal do", "ghee") is None


def test_count_before_ingredient_is_pieces() -> None:
    p = lexicon.parse_amount("chaar elaichi daal do", "cardamom")
    assert p is not None and (p.qty.min, p.qty.unit) == (4, "piece")


def test_word_boundaries_do_not_match_inside_words() -> None:
    assert lexicon.find_ingredient("ghewar banayenge") is None
    assert lexicon.find_ingredient("teliya") is None


def test_unknown_ingredient_gets_the_other_range() -> None:
    p = lexicon.default_amount("mystery")
    assert p.confidence == 0.3 and p.qty.unit == "tbsp"


def test_ratio_and_base_units() -> None:
    assert (
        lexicon.ratio(Quantity(min=1, max=1, unit="tbsp"), Quantity(min=15, max=15, unit="ml")) == 1
    )
    assert (
        lexicon.ratio(Quantity(min=1, max=1, unit="g"), Quantity(min=1, max=1, unit="ml")) is None
    )
    assert lexicon.from_base(1500, 2000, "ml").unit == "l"


def test_units_lexicon_tool_always_returns_a_range() -> None:
    out = lexicon.units_lexicon("gibberish", "sugar")
    assert out["min"] <= out["max"] and out["provenance"] == "inferred"


@pytest.mark.parametrize(
    ("text", "level"),
    [
        ("dheemi aanch pe", "low"),
        ("तेज़ आंच", "high"),
        ("medium flame", "medium"),
        ("kuch nahi", None),
    ],
)
def test_heat(text: str, level: str | None) -> None:
    assert lexicon.heat_of(text) == level


def test_safety_notes() -> None:
    notes = lexicon.safety_notes(["ghee", "pressure cooker ki seeti"])
    assert len(notes) == 2
    assert lexicon.safety_notes(["carrot"]) == []
