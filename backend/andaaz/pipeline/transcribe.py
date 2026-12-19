"""Stage 2, speech to text with Amazon Transcribe (batch).

Multi-language identification over en-IN and hi-IN, word timestamps, an optional custom
vocabulary per language and speaker labels. AWS docs do not say whether speaker labels
work together with multi-language identification, so if the job is rejected for that we
retry without them and let the labeller infer who is speaking.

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

from andaaz.schemas import Transcript, Word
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


def transcribe(
    audio_path: Path,
    job_id: str,
    settings: Settings,
    storage: Storage,
    *,
    fixture: Path | None = None,
) -> Transcript:
    if settings.transcribe == "fixture" or fixture is not None:
        path = fixture or (
            Path(settings.transcript_fixture) if settings.transcript_fixture else None
        )
        if path is None or not path.is_file():
            raise TranscribeError("TRANSCRIBE=fixture but no transcript fixture was given")
        return load_fixture(path)
    audio_key = f"work/{job_id}/audio.wav"
    storage.upload_file(audio_key, audio_path, "audio/wav")
    return transcribe_aws(audio_key, job_id, settings, storage)
