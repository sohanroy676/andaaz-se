import json
from pathlib import Path
from typing import Any

import pytest

from andaaz import models
from andaaz.demo import demo_transcript
from andaaz.pipeline import transcribe as tx
from andaaz.settings import Settings
from andaaz.storage import LocalStorage


def item(word: str, t: float, spk: str = "spk_0", lang: str = "hi-IN") -> dict[str, Any]:
    return {
        "type": "pronunciation",
        "start_time": str(t),
        "end_time": str(t + 0.3),
        "speaker_label": spk,
        "language_code": lang,
        "alternatives": [{"content": word, "confidence": "0.9"}],
    }


def test_parse_attaches_punctuation_and_keeps_scripts() -> None:
    data = {
        "results": {
            "language_identification": [{"code": "hi-IN", "score": "0.8"}],
            "items": [
                item("थोड़ा", 1.0),
                item("ghee", 1.4, lang="en-IN"),
                {"type": "punctuation", "alternatives": [{"content": "?"}]},
            ],
        }
    }
    t = tx.parse_transcribe_json(data)
    assert [w.text for w in t.words] == ["थोड़ा", "ghee?"]
    assert t.languages == ["en-IN", "hi-IN"]
    assert t.speaker_labels


def test_demo_fixture_parses() -> None:
    t = tx.parse_transcribe_json(demo_transcript())
    assert len(t.words) > 50 and {w.speaker for w in t.words} == {"spk_0", "spk_1"}


def test_job_settings() -> None:
    s = Settings(transcribe_vocab_hi="andaaz-hi")
    with_spk = tx.job_settings(s, speakers=True)
    assert with_spk["LanguageOptions"] == ["en-IN", "hi-IN"]
    assert with_spk["Settings"]["ShowSpeakerLabels"] is True
    assert with_spk["LanguageIdSettings"] == {"hi-IN": {"VocabularyName": "andaaz-hi"}}
    assert "Settings" not in tx.job_settings(s, speakers=False)


class FakeS3Storage(LocalStorage):
    def s3_uri(self, key: str) -> str | None:
        return f"s3://bucket/{key}"


class BadRequestException(Exception):
    pass


class FakeTranscribe:
    def __init__(self, reject_speakers: bool, final: str = "COMPLETED") -> None:
        self.reject_speakers = reject_speakers
        self.final = final
        self.started: list[dict[str, Any]] = []
        self.polls = 0

    def start_transcription_job(self, **kw: Any) -> None:
        self.started.append(kw)
        if self.reject_speakers and "Settings" in kw:
            raise BadRequestException(
                "ShowSpeakerLabels not supported with IdentifyMultipleLanguages"
            )

    def get_transcription_job(self, TranscriptionJobName: str) -> dict[str, Any]:
        self.polls += 1
        status = "IN_PROGRESS" if self.polls < 2 else self.final
        return {
            "TranscriptionJob": {"TranscriptionJobStatus": status, "FailureReason": "bad audio"}
        }


def test_aws_retries_without_speaker_labels(tmp_path: Path) -> None:
    storage = FakeS3Storage(tmp_path, "http://x")
    storage.put_bytes(
        "work/j1/transcribe.json", json.dumps({"results": {"items": [item("ghee", 1)]}}).encode()
    )
    client = FakeTranscribe(reject_speakers=True)
    t = tx.transcribe_aws(
        "work/j1/audio.wav",
        "j1",
        Settings(s3_bucket="b"),
        storage,
        client=client,
        sleep=lambda s: None,
    )
    assert [w.text for w in t.words] == ["ghee"]
    assert len(client.started) == 2 and "Settings" not in client.started[1]


def test_aws_failure_is_reported(tmp_path: Path) -> None:
    storage = FakeS3Storage(tmp_path, "http://x")
    client = FakeTranscribe(reject_speakers=False, final="FAILED")
    with pytest.raises(tx.TranscribeError, match="bad audio"):
        tx.transcribe_aws(
            "work/j1/audio.wav", "j1", Settings(), storage, client=client, sleep=lambda s: None
        )


def test_aws_needs_s3(tmp_path: Path) -> None:
    with pytest.raises(tx.TranscribeError, match="STORAGE=s3"):
        tx.transcribe_aws("k", "j", Settings(), LocalStorage(tmp_path, "http://x"))


def test_fixture_mode_without_fixture_fails(tmp_path: Path) -> None:
    with pytest.raises(tx.TranscribeError):
        tx.transcribe(
            tmp_path / "a.wav",
            "j",
            Settings(transcribe="fixture"),
            LocalStorage(tmp_path, "http://x"),
        )


def test_parse_clock() -> None:
    assert tx.parse_clock("01:23") == 83
    assert tx.parse_clock("1:02:03") == 3723
    assert tx.parse_clock("83.5") == 83.5
    assert tx.parse_clock("12s") == 12
    with pytest.raises(ValueError):
        tx.parse_clock("soon")


def seg(start: str, end: str, text: str, speaker: str = "cook") -> dict[str, Any]:
    return {"start": start, "end": end, "text": text, "speaker": speaker, "language": "mixed"}


def test_segments_become_words_without_overlap_or_overrun() -> None:
    segments = tx.SpokenSegments.model_validate(
        {
            "segments": [
                seg("00:10", "00:20", "ab thoda sa ghee daalo"),  # ends after the next one starts
                seg("00:12", "00:14", "kitna?", "filmer"),
                seg("bad", "00:30", "skipped"),
                seg("00:58", "00:50", "end before start"),  # clamped to audio length
                seg("00:20", "00:25", "   "),
            ]
        }
    )
    t = tx.segments_to_transcript(segments, duration=60)
    texts = [w.text for w in t.words]
    assert texts[:5] == ["ab", "thoda", "sa", "ghee", "daalo"] and "skipped" not in texts
    first = [w for w in t.words if w.speaker == "spk_0"][:5]
    assert first[-1].end <= 12, "first segment is cut at the next segment's start"
    assert all(0 <= w.start < w.end <= 60 for w in t.words)
    assert {w.speaker for w in t.words} == {"spk_0", "spk_1"}
    assert t.languages == [] and t.speaker_labels


def test_gemini_transcription_is_refused_in_private_mode(tmp_path: Path) -> None:
    with pytest.raises(tx.TranscribeError, match="Private mode"):
        tx.transcribe(
            tmp_path / "a.wav",
            "j",
            Settings(transcribe="gemini"),
            LocalStorage(tmp_path, "http://x"),
            private_mode=True,
        )


def test_whisper_words_keep_their_times(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    styles: list[str] = []

    def fake(settings: Settings, audio: Path, style: str) -> list[models.HeardWord]:
        styles.append(style)
        return [models.HeardWord("ghee", 1.2, 1.5, 0.9)]

    monkeypatch.setattr(models, "whisper_transcribe", fake)
    result = tx.transcribe(
        tmp_path / "a.wav",
        "j",
        Settings(transcribe="whisper"),
        LocalStorage(tmp_path, "http://x"),
        private_mode=True,  # local, so allowed
    )
    assert (result.words[0].start, result.words[0].end) == (1.2, 1.5)
    assert result.languages == ["hi-IN"] and not result.speaker_labels
    assert "।" in styles[0], "a punctuated Hindi example is what makes phrases split"


def test_whisper_hearing_nothing_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(models, "whisper_transcribe", lambda *args: [])
    with pytest.raises(tx.TranscribeError, match="no words"):
        tx.transcribe_whisper(tmp_path / "a.wav", Settings(transcribe="whisper"))


def test_installed_audio_library_works_with_whisper(tmp_path: Path) -> None:
    """A newer `av` once broke faster-whisper's audio reading; no model is needed to see it."""
    import wave

    from faster_whisper.audio import decode_audio

    path = tmp_path / "tone.wav"
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"\x00\x00" * 16000)
    assert len(decode_audio(str(path))) == 16000
