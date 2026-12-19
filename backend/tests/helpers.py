"""Test builders and a fake model. Tests never call Gemini, Bedrock, Transcribe or S3."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from andaaz.models import Media, ModelClient, ModelUnavailable, T
from andaaz.schemas import (
    CueType,
    FrameStat,
    LabeledUtterance,
    MediaInfo,
    Transcript,
    UtteranceLabel,
    Word,
)


class FakeModel(ModelClient):
    """Replies by task name (exact, then prefix). A reply may be a dict, a model, a callable
    (prompt, media) -> reply, or an exception to raise."""

    def __init__(self, replies: dict[str, Any] | None = None, name: str = "fake") -> None:
        self.replies = replies or {}
        self.name = name
        self.calls: list[tuple[str, int]] = []

    def structured(
        self,
        task: str,
        prompt: str,
        output: type[T],
        media: Sequence[Media] = (),
        tools: Sequence[Any] = (),
    ) -> T:
        self.calls.append((task, len(media)))
        reply = self.replies.get(task)
        if reply is None:
            reply = next((v for k, v in self.replies.items() if task.startswith(k)), None)
        if reply is None:
            raise ModelUnavailable(task)
        if isinstance(reply, Exception):
            raise reply
        if isinstance(reply, Callable):  # type: ignore[arg-type]
            reply = reply(prompt, media)
        if isinstance(reply, dict):
            return output.model_validate(reply)
        return output.model_validate(reply.model_dump())


def lu(
    uid: str,
    start: float,
    text: str,
    cue: CueType,
    *,
    end: float | None = None,
    speaker: str | None = "spk_0",
    **label: Any,
) -> LabeledUtterance:
    return LabeledUtterance(
        id=uid,
        start=start,
        end=end if end is not None else start + 2.0,
        text=text,
        speaker=speaker,
        label=UtteranceLabel(id=uid, cue_type=cue, **label),
    )


def media(duration: float, cuts: list[float] | None = None, fps: int = 2) -> MediaInfo:
    stats = [
        FrameStat(t=i / fps, sharpness=100.0 + (i % 7) * 10, motion=float(i % 5))
        for i in range(int(duration * fps) + 1)
    ]
    return MediaInfo(
        duration=duration,
        fps=24,
        video_path="video.mp4",
        audio_path="audio.wav",
        cuts=cuts or [],
        frame_stats=stats,
    )


def transcript(*lines: tuple[float, str, str | None], gap: float = 0.3) -> Transcript:
    """Each line is (start, text, speaker); words are spread `gap` seconds apart."""
    words: list[Word] = []
    for start, text, speaker in lines:
        t = start
        for w in text.split():
            words.append(Word(text=w, start=t, end=t + gap * 0.8, speaker=speaker))
            t += gap
    return Transcript(words=words, speaker_labels=any(s for _, _, s in lines))
