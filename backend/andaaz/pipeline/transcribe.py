"""Stage 2, speech to text with Amazon Transcribe (batch).

Multi-language identification over en-IN and hi-IN, word timestamps, an optional custom
vocabulary per language and speaker labels. AWS docs do not say whether speaker labels
work together with multi-language identification, so if the job is rejected for that we
retry without them and let the labeller infer who is speaking.

`TRANSCRIBE=whisper` runs Whisper on this computer and `TRANSCRIBE=gemini` asks Gemini.
`TRANSCRIBE=fixture` reads a transcript JSON (Transcribe's own output format) instead.
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

from andaaz.prompts import render
from andaaz.schemas import SpokenSegments, Transcript, Word
from andaaz.settings import Settings
from andaaz.storage import Storage

log = logging.getLogger(__name__)

LANGUAGES = ["en-IN", "hi-IN"]
MAX_SPEAKERS = 3


class TranscribeError(Exception):
    pass


def parse_transcribe_json(data: dict[str, Any]) -> Transcript:
    """Turn Transcribe's output JSON into words with times, speaker and language.

    Punctuation items have no times; they are attached to the previous word.
    """
    results = data.get("results", data)
    words: list[Word] = []
    for item in results.get("items", []):
        alt = (item.get("alternatives") or [{}])[0]
        content = str(alt.get("content", "")).strip()
        if not content:
            continue
        if item.get("type") == "punctuation":
            if words:
                words[-1] = words[-1].model_copy(update={"text": words[-1].text + content})
            continue
        words.append(
            Word(
                text=content,
                start=float(item["start_time"]),
                end=float(item["end_time"]),
                confidence=float(alt.get("confidence", 1.0) or 0.0),
                speaker=item.get("speaker_label"),
                lang=item.get("language_code"),
            )
        )
    codes = {
        str(x.get("code") or x.get("language_code"))
        for x in results.get("language_identification", [])
        if x.get("code") or x.get("language_code")
    }
    codes |= {w.lang for w in words if w.lang}
    languages = sorted(codes)
    if not languages and results.get("language_code"):
        languages = [str(results["language_code"])]
    has_speakers = any(w.speaker for w in words)
    return Transcript(words=words, languages=languages, speaker_labels=has_speakers)


def load_fixture(path: Path) -> Transcript:
    data = json.loads(path.read_text("utf-8"))
    if "words" in data:
        return Transcript.model_validate(data)
    return parse_transcribe_json(data)


def job_settings(settings: Settings, *, speakers: bool) -> dict[str, Any]:
    params: dict[str, Any] = {
        "IdentifyMultipleLanguages": True,
        "LanguageOptions": LANGUAGES,
    }
    lang_settings: dict[str, Any] = {}
    if settings.transcribe_vocab_hi:
        lang_settings["hi-IN"] = {"VocabularyName": settings.transcribe_vocab_hi}
    if settings.transcribe_vocab_en:
        lang_settings["en-IN"] = {"VocabularyName": settings.transcribe_vocab_en}
    if lang_settings:
        params["LanguageIdSettings"] = lang_settings
    if speakers:
        params["Settings"] = {"ShowSpeakerLabels": True, "MaxSpeakerLabels": MAX_SPEAKERS}
    return params


def transcribe_aws(
    audio_key: str,
    job_id: str,
    settings: Settings,
    storage: Storage,
    *,
    client: Any = None,
    sleep: Callable[[float], None] = time.sleep,
    timeout_s: float = 1800,
) -> Transcript:
    uri = storage.s3_uri(audio_key)
    if uri is None:
        raise TranscribeError("Amazon Transcribe needs STORAGE=s3 (it reads audio from S3)")
    import boto3

    tx: Any = client or boto3.client("transcribe", region_name=settings.aws_region)
    output_key = f"work/{job_id}/transcribe.json"
    name = f"andaaz-{job_id}-{uuid.uuid4().hex[:6]}"
    base: dict[str, Any] = {
        "TranscriptionJobName": name,
        "Media": {"MediaFileUri": uri},
        "MediaFormat": "wav",
        "OutputBucketName": settings.s3_bucket,
        "OutputKey": output_key,
    }
    try:
        tx.start_transcription_job(**base, **job_settings(settings, speakers=True))
    except Exception as exc:  # BadRequestException: speaker labels with language ID
        if "BadRequest" not in type(exc).__name__ and "BadRequest" not in str(exc):
            raise
        log.warning("Transcribe rejected speaker labels with language ID; retrying without")
        base["TranscriptionJobName"] = name + "-ns"
        tx.start_transcription_job(**base, **job_settings(settings, speakers=False))
    waited = 0.0
    delay = 5.0
    while True:
        job = tx.get_transcription_job(TranscriptionJobName=base["TranscriptionJobName"])
        status = job["TranscriptionJob"]["TranscriptionJobStatus"]
        if status == "COMPLETED":
            break
        if status == "FAILED":
            reason = job["TranscriptionJob"].get("FailureReason", "unknown")
            raise TranscribeError(f"Transcribe failed: {reason}")
        if waited > timeout_s:
            raise TranscribeError("Transcribe timed out")
        sleep(delay)
        waited += delay
        delay = min(delay * 1.5, 20.0)
    data = json.loads(storage.get_bytes(output_key))
    transcript = parse_transcribe_json(data)
    if not transcript.words:
        raise TranscribeError("Transcribe heard no words; is the cook audible?")
    return transcript


def parse_clock(value: str) -> float:
    """`01:23`, `1:02:03`, `83`, `83.5` or `83s` to seconds."""
    text = value.strip().lower().rstrip("s")
    try:
        parts = [float(p) for p in text.split(":")]
    except ValueError as exc:
        raise ValueError(f"bad time {value!r}") from exc
    seconds = 0.0
    for p in parts:
        seconds = seconds * 60 + p
    return seconds


_LANG = {"hi": "hi-IN", "en": "en-IN"}


def segments_to_transcript(segments: SpokenSegments, duration: float) -> Transcript:
    """Spread each segment's words evenly over its time span (Gemini gives segment times, not
    word times). Segments are clipped so they never overlap or pass the end of the audio."""
    rows = []
    for seg in segments.segments:
        text = seg.text.strip()
        if not text:
            continue
        try:
            start, end = parse_clock(seg.start), parse_clock(seg.end)
        except ValueError:
            continue
        rows.append((start, end, seg, text))
    rows.sort(key=lambda r: r[0])
    words: list[Word] = []
    for i, (start, end, seg, text) in enumerate(rows):
        tokens = text.split()
        limit = rows[i + 1][0] if i + 1 < len(rows) else duration
        start = min(max(start, 0.0), max(duration - 0.1, 0.0))
        if end <= start:
            end = start + 0.4 * len(tokens)
        end = min(end, limit, duration) if limit > start else start + 0.1
        end = max(end, start + 0.1)
        step = (end - start) / len(tokens)
        for j, tok in enumerate(tokens):
            words.append(
                Word(
                    text=tok,
                    start=round(start + j * step, 2),
                    end=round(start + (j + 0.85) * step, 2),
                    confidence=0.8,
                    speaker="spk_0" if seg.speaker == "cook" else "spk_1",
                    lang=_LANG.get(seg.language),
                )
            )
    langs = sorted({w.lang for w in words if w.lang})
    return Transcript(words=words, languages=langs, speaker_labels=bool(words))


def transcribe_gemini(audio_path: Path, duration: float, settings: Settings) -> Transcript:
    from andaaz.models import gemini_transcribe
    from andaaz.pipeline.ingest import run_ffmpeg

    mp3 = audio_path.with_suffix(".mp3")  # 48 kbps mono: 15 min is about 5 MB
    run_ffmpeg(["-y", "-i", str(audio_path), "-ac", "1", "-b:a", "48k", str(mp3)])
    segments = gemini_transcribe(
        settings, mp3.read_bytes(), "audio/mp3", render("transcribe"), private_mode=False
    )
    transcript = segments_to_transcript(segments, duration)
    if not transcript.words:
        raise TranscribeError("Gemini heard no words; is the cook audible?")
    return transcript


def kitchen_words() -> str:
    """The custom vocabulary, passed to Whisper as hints."""
    folder = Path(__file__).resolve().parents[1] / "lexicon"
    words: list[str] = []
    for name in ("vocab-hi.txt", "vocab-en.txt"):
        words += (folder / name).read_text("utf-8").split()
    return " ".join(words)


def transcribe_whisper(audio_path: Path, settings: Settings) -> Transcript:
    """Word times, but no speaker labels: the labeller infers who is speaking."""
    from andaaz.models import whisper_transcribe

    lang = _LANG[settings.whisper_language]
    words = [
        Word(text=w.text, start=w.start, end=w.end, confidence=w.probability, lang=lang)
        for w in whisper_transcribe(settings, audio_path, kitchen_words())
    ]
    if not words:
        raise TranscribeError("Whisper heard no words; is the cook audible?")
    return Transcript(words=words, languages=[lang], speaker_labels=False)


def transcribe(
    audio_path: Path,
    job_id: str,
    settings: Settings,
    storage: Storage,
    *,
    fixture: Path | None = None,
    private_mode: bool = False,
    duration: float = 0.0,
) -> Transcript:
    if settings.transcribe == "fixture" or fixture is not None:
        path = fixture or (
            Path(settings.transcript_fixture) if settings.transcript_fixture else None
        )
        if path is None or not path.is_file():
            raise TranscribeError("TRANSCRIBE=fixture but no transcript fixture was given")
        return load_fixture(path)
    if settings.transcribe == "whisper":
        return transcribe_whisper(audio_path, settings)
    if settings.transcribe == "gemini":
        if private_mode:
            raise TranscribeError(
                "Private mode cannot use Gemini transcription (audio would leave AWS); "
                "use TRANSCRIBE=aws"
            )
        return transcribe_gemini(audio_path, duration, settings)
    audio_key = f"work/{job_id}/audio.wav"
    storage.upload_file(audio_key, audio_path, "audio/wav")
    return transcribe_aws(audio_key, job_id, settings, storage)
