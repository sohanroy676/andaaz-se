from helpers import lu, media

from andaaz.pipeline.timeline import build_timeline
from andaaz.pipeline.windows import build_windows
from andaaz.schemas import CueType as C


def windows_for(items, m):  # type: ignore[no-untyped-def]
    tl = build_timeline(items, m)
    return {w.utterance_id: w for w in build_windows(items, tl, m)}


def test_quantity_window_is_minus3_plus6_and_clamped() -> None:
    items = [lu("u1", 1, "thoda sa ghee", C.QUANTITY, end=2, ingredient="ghee")]
    w = windows_for(items, media(60))["u1"]
    assert (w.t0, w.t1) == (0, 8)
    assert 1 <= len(w.frames) <= 3 and all(0 <= f <= 8 for f in w.frames)


def test_until_window_reaches_step_end_with_dense_frames() -> None:
    """Not a fixed window around the words: frames run to the next action."""
    items = [
        lu("u1", 30, "pyaaz daalo", C.ACTION),
        lu("u2", 40, "bhuno jab tak golden brown", C.UNTIL_STATE, target_state="golden brown"),
        lu("u3", 330, "tamatar daalo", C.ACTION),
    ]
    w = windows_for(items, media(400))["u2"]
    assert (w.t0, w.t1) == (40, 330)
    assert max(w.frames) >= 328
    dense = [f for f in w.frames if f >= 315]
    assert len(dense) >= 3
    gaps = [b - a for a, b in zip(w.frames, w.frames[1:], strict=False) if b < 315]
    assert all(g <= 17 for g in gaps)


def test_confirm_frames_join_the_until() -> None:
    items = [
        lu("u1", 0, "gajar daalo", C.ACTION),
        lu("u2", 5, "jab tak gehra", C.UNTIL_STATE),
        lu("u3", 100, "ho gaya", C.CONFIRM, links_to="u2"),
        lu("u4", 150, "doodh daalo", C.ACTION),
    ]
    ws = windows_for(items, media(200))
    assert "u3" not in ws
    assert any(97 <= f <= 105 for f in ws["u2"].frames)


def test_duration_and_sensory_have_no_frames() -> None:
    items = [
        lu("u1", 0, "gajar daalo", C.ACTION),
        lu("u2", 5, "das minute", C.DURATION),
        lu("u3", 8, "khushboo", C.SENSORY),
    ]
    assert set(windows_for(items, media(30))) == {"u1"}


def test_frames_snap_to_sharp_frames_without_stats() -> None:
    m = media(100)
    m.frame_stats = []
    items = [lu("u1", 0, "gajar daalo", C.ACTION), lu("u2", 5, "jab tak gehra", C.UNTIL_STATE)]
    w = windows_for(items, m)["u2"]
    assert w.frames and w.frames[-1] == 100
