from helpers import FakeModel, transcript

from andaaz.models import ModelError
from andaaz.pipeline import utterances as ut
from andaaz.schemas import CueType, Utterance


def u(text: str, speaker: str | None = "spk_0", uid: str = "u001", start: float = 0.0) -> Utterance:
    return Utterance(id=uid, start=start, end=start + 1, text=text, speaker=speaker)


def test_split_at_pause_and_speaker_change() -> None:
    t = transcript(
        (0, "thoda sa ghee daalo", "spk_0"), (5, "kitna", "spk_1"), (5.3 + 0.9, "bas itna", "spk_0")
    )
    parts = ut.split(t)
    assert [p.text for p in parts] == ["thoda sa ghee daalo", "kitna", "bas itna"]
    assert [p.id for p in parts] == ["u001", "u002", "u003"]


def test_unfinished_jab_tak_merges_across_a_pause() -> None:
    t = transcript((0, "chalate raho jab tak", "spk_0"), (2.5, "rang badal na jaaye", "spk_0"))
    parts = ut.split(t)
    assert len(parts) == 1 and parts[0].text == "chalate raho jab tak rang badal na jaaye"


def test_devanagari_unfinished_clause_merges() -> None:
    t = transcript((0, "भूनते रहो जब तक", "spk_0"), (2.0, "रंग न बदल जाए", "spk_0"))
    assert len(ut.split(t)) == 1


def test_question_mark_ends_an_utterance() -> None:
    t = transcript((0, "kitna ghee? bas itna", None), gap=0.3)
    assert len(ut.split(t)) == 2


def test_until_target_strips_the_verb_tail() -> None:
    assert ut.until_target("chalate raho jab tak rang badal na jaaye") == "rang badal"
    assert ut.until_target("जब तक रंग न बदल जाए") == "रंग न बदल"
    assert ut.until_target("until golden brown") == "golden brown"


def test_regex_labels_cover_the_cues() -> None:
    cook = "spk_0"
    assert ut.regex_label(u("thoda sa ghee daalo"), cook).cue_type == CueType.QUANTITY
    until = ut.regex_label(u("bhuno jab tak golden brown na ho jaye"), cook)
    assert until.cue_type == CueType.UNTIL_STATE and until.target_state == "golden brown"
    q = ut.regex_label(u("kitna ghee?", speaker="spk_1"), cook)
    assert q.cue_type == CueType.QUESTION and q.speaker_role == "filmer" and q.ingredient == "ghee"
    assert ut.regex_label(u("das minute lagenge"), cook).duration_min == 10
    assert ut.regex_label(u("दस मिनट"), cook).cue_type == CueType.DURATION
    assert ut.regex_label(u("bas ho gaya"), cook).cue_type == CueType.CONFIRM
    assert ut.regex_label(u("khushboo aane lagegi"), cook).cue_type == CueType.SENSORY
    assert ut.regex_label(u("aaj mausam accha hai"), cook).cue_type == CueType.CHATTER


def test_aise_chalao_is_a_technique_not_an_amount() -> None:
    lab = ut.regex_label(u("aise chalao"), "spk_0")
    assert lab.gesture == "technique" and lab.cue_type != CueType.QUANTITY


def test_itna_is_a_quantity_gesture() -> None:
    lab = ut.regex_label(u("bas itna"), "spk_0")
    assert lab.cue_type == CueType.QUANTITY and lab.gesture == "quantity"


def test_answer_links_to_filmer_question_and_inherits_ingredient() -> None:
    t = transcript(
        (0, "kitna ghee?", "spk_1"), (3, "bas itna", "spk_0"), (20, "dekho ab ho gaya", "spk_0")
    )
    labeled = ut.label(ut.split(t), t, FakeModel())
    q, a, _ = labeled
    assert a.label.links_to == q.id and a.label.ingredient == "ghee"


def test_confirm_links_to_the_last_until() -> None:
    t = transcript((0, "bhuno jab tak golden na ho jaye", "spk_0"), (300, "bas ho gaya", "spk_0"))
    first, confirm = ut.label(ut.split(t), t, FakeModel())
    assert confirm.label.links_to == first.id


def test_llm_labels_win_but_regex_fills_gaps_and_overrides_chatter() -> None:
    t = transcript((0, "thoda sa ghee daalo", "spk_0"), (10, "jab tak golden na ho jaye", "spk_0"))
    model = FakeModel(
        {
            "labels": {
                "labels": [
                    {"id": "u001", "cue_type": "ACTION", "ingredient": "Desi Ghee"},
                    {"id": "u002", "cue_type": "CHATTER"},
                ]
            }
        }
    )
    a, b = ut.label(ut.split(t), t, model)
    assert a.label.cue_type == CueType.ACTION and a.label.ingredient == "ghee" and a.label.phrase
    assert b.label.cue_type == CueType.UNTIL_STATE


def test_model_failure_falls_back_to_regex() -> None:
    t = transcript((0, "thoda sa ghee daalo", "spk_0"))
    (only,) = ut.label(ut.split(t), t, FakeModel({"labels": ModelError("rate limited")}))
    assert only.label.cue_type == CueType.QUANTITY


def test_mixed_script_utterance() -> None:
    lab = ut.regex_label(u("अब thoda sa घी daalo"), "spk_0")
    assert lab.ingredient == "ghee" and lab.cue_type == CueType.QUANTITY


def test_empty_transcript() -> None:
    t = transcript()
    assert ut.label(ut.split(t), t, FakeModel()) == []
