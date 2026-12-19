from helpers import lu, media

from andaaz.pipeline.timeline import build_timeline
from andaaz.schemas import CueType as C


def test_delayed_until_stays_open_to_the_end_of_the_step() -> None:
    """Required regression: "jab tak golden brown" said at t=40, the state shows minutes later.
    The condition must reach the next action, not end near the words."""
    items = [
        lu("u1", 30, "pyaaz daalo", C.ACTION),
        lu(
            "u2",
            40,
            "bhuno jab tak golden brown na ho jaye",
            C.UNTIL_STATE,
            target_state="golden brown",
        ),
        lu("u3", 330, "ab tamatar daalo", C.ACTION),
    ]
    tl = build_timeline(items, media(400))
    first = tl.steps[0]
    assert (first.start, first.end) == (30, 330)
    (cond,) = first.conditions
    assert cond.end == 330 and cond.closed_by == "next_action"


def test_confirm_closes_the_condition() -> None:
    items = [
        lu("u1", 0, "gajar daalo", C.ACTION),
        lu("u2", 5, "jab tak rang badal na jaaye", C.UNTIL_STATE, target_state="rang badal"),
        lu("u3", 200, "dekho ab ho gaya", C.CONFIRM, links_to="u2"),
        lu("u4", 260, "doodh daalo", C.ACTION),
    ]
    cond = build_timeline(items, media(300)).steps[0].conditions[0]
    assert cond.closed_by == "confirm" and cond.end == 202 and cond.confirm_id == "u3"


def test_video_ending_mid_jab_tak() -> None:
    items = [
        lu("u1", 0, "halwa bhuno", C.ACTION),
        lu("u2", 10, "jab tak ghee alag na ho", C.UNTIL_STATE, target_state="ghee alag"),
    ]
    tl = build_timeline(items, media(90))
    cond = tl.steps[-1].conditions[0]
    assert cond.closed_by == "video_end" and cond.end == 90


def test_recording_cut_marks_time_unknown_and_closes_after_the_cut() -> None:
    items = [
        lu("u1", 0, "gajar daalo", C.ACTION),
        lu("u2", 5, "jab tak gehra na ho", C.UNTIL_STATE, target_state="gehra"),
        lu("u3", 100, "doodh daalo", C.ACTION),
    ]
    tl = build_timeline(items, media(120, cuts=[60]))
    step = tl.steps[0]
    assert step.spans_cut
    assert step.conditions[0].closed_by == "cut" and step.conditions[0].end == 70


def test_action_on_another_vessel_while_waiting_goes_meanwhile() -> None:
    items = [
        lu("u1", 0, "kadhai mein gajar daalo", C.ACTION, vessel="kadhai"),
        lu("u2", 4, "jab tak naram na ho", C.UNTIL_STATE, vessel="kadhai"),
        lu("u3", 30, "patila mein doodh ubaalo", C.ACTION, vessel="patila"),
        lu("u4", 120, "ab doodh kadhai mein daalo", C.ACTION, vessel="kadhai"),
    ]
    tl = build_timeline(items, media(200))
    tracks = [(s.track, s.vessel) for s in tl.steps]
    assert tracks == [("main", "kadhai"), ("meanwhile", "patila"), ("main", "kadhai")]
    assert tl.steps[0].end == 120


def test_quick_actions_share_a_step_and_first_cue_opens_one() -> None:
    items = [
        lu("u0", 1, "aaj halwa banayenge", C.CHATTER),
        lu("u1", 5, "kadhai garam karo", C.ACTION),
        lu("u2", 9, "thoda sa ghee daalo", C.QUANTITY, ingredient="ghee"),
        lu("u3", 40, "gajar daalo", C.ACTION),
    ]
    tl = build_timeline(items, media(60))
    assert [s.utterance_ids for s in tl.steps] == [["u0", "u1", "u2"], ["u3"]]


def test_prerequisite_from_prepared_ingredient() -> None:
    items = [lu("u1", 0, "kaddukas ki hui gajar daalo", C.ACTION, ingredient="carrot")]
    (p,) = build_timeline(items, media(30)).prerequisites
    assert p.ingredient == "carrot" and "grated" in p.text


def test_no_utterances() -> None:
    tl = build_timeline([], media(10))
    assert tl.steps == []
