"""The only place that talks to language and vision models.

`MODEL=gemini|nova|offline|replay`. `NOVA_FALLBACK=true` lets Gemini fall back to Bedrock.
 Private mode always gets Nova (Bedrock) and can never
reach Gemini: `get_model` does not build a Gemini client then, and the Gemini client
refuses to run for a private job as a second guard.

Every model call goes through Strands Agents, so swapping providers needs no code change.
Stages call `structured(task, prompt, OutputModel, media)`; `task` names the call
("labels", "vision:step3", "recipe") and is the key for recorded replies.
"""

from __future__ import annotations

import importlib.util
import json
import logging
import os
import re
import sys
import time
from abc import ABC, abstractmethod
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, TypeVar

from pydantic import BaseModel

from andaaz.schemas import SpokenSegments
from andaaz.settings import Settings

log = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class ModelUnavailable(Exception):
    """No model is configured (offline) or no recorded reply exists; use the fallback."""


class ModelError(Exception):
    """A configured model failed after retries."""


@dataclass(frozen=True)
class Media:
    data: bytes
    kind: Literal["image", "video"] = "image"
    fmt: str = "jpeg"
    label: str = ""


class ModelClient(ABC):
    name: str = "model"

    @abstractmethod
    def structured(
        self,
        task: str,
        prompt: str,
        output: type[T],
        media: Sequence[Media] = (),
        tools: Sequence[Any] = (),
    ) -> T: ...

    @property
    def used(self) -> str:
        """Which model actually answered the last call (a router may have fallen back)."""
        return self.name


class OfflineModel(ModelClient):
    """No model: every stage uses its deterministic fallback."""

    name = "offline"

    def structured(
        self,
        task: str,
        prompt: str,
        output: type[T],
        media: Sequence[Media] = (),
        tools: Sequence[Any] = (),
    ) -> T:
        raise ModelUnavailable(task)


def _task_file(task: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", task) + ".json"


class ReplayModel(ModelClient):
    """Recorded replies from a directory (offline demo and fixtures)."""

    name = "replay"

    def __init__(self, directory: Path) -> None:
        self.directory = directory

    def structured(
        self,
        task: str,
        prompt: str,
        output: type[T],
        media: Sequence[Media] = (),
        tools: Sequence[Any] = (),
    ) -> T:
        path = self.directory / _task_file(task)
        if not path.is_file():
            raise ModelUnavailable(task)
        return output.model_validate_json(path.read_text(encoding="utf-8"))


class RecordingModel(ModelClient):
    """Saves every reply of the wrapped model, so a good run can be replayed in the demo."""

    def __init__(self, inner: ModelClient, directory: Path) -> None:
        self.inner = inner
        self.directory = directory
        self.name = inner.name

    @property
    def used(self) -> str:
        return self.inner.used

    def structured(
        self,
        task: str,
        prompt: str,
        output: type[T],
        media: Sequence[Media] = (),
        tools: Sequence[Any] = (),
    ) -> T:
        reply = self.inner.structured(task, prompt, output, media, tools)
        self.directory.mkdir(parents=True, exist_ok=True)
        (self.directory / _task_file(task)).write_text(reply.model_dump_json(indent=2), "utf-8")
        return reply


class StrandsModel(ModelClient):
    """Gemini (AI Studio) or Nova 2 Lite (Bedrock) through a Strands agent."""

    def __init__(
        self, provider: Literal["gemini", "nova"], settings: Settings, *, private_mode: bool
    ) -> None:
        if provider == "gemini" and private_mode:
            raise PermissionError("Private mode must never use Gemini")
        if provider == "gemini" and not settings.gemini_api_key:
            raise ModelError("GEMINI_API_KEY is not set")
        self.provider = provider
        self.settings = settings
        self.name = settings.gemini_model if provider == "gemini" else settings.bedrock_model_id
        self._model: Any = None

    def _strands_model(self) -> Any:
        if self._model is None:
            if self.provider == "gemini":
                from strands.models.gemini import GeminiModel

                self._model = GeminiModel(
                    client_args={"api_key": self.settings.gemini_api_key},
                    model_id=self.settings.gemini_model,
                    params={"temperature": 0.2},
                )
            else:
                from strands.models.bedrock import BedrockModel

                self._model = BedrockModel(
                    model_id=self.settings.bedrock_model_id,
                    region_name=self.settings.aws_region,
                    temperature=0.2,
                )
        return self._model

    def structured(
        self,
        task: str,
        prompt: str,
        output: type[T],
        media: Sequence[Media] = (),
        tools: Sequence[Any] = (),
    ) -> T:
        from strands import Agent

        content: list[Any] = [{"text": prompt}]
        for item in media:
            if item.label:
                content.append({"text": item.label})
            content.append({item.kind: {"format": item.fmt, "source": {"bytes": item.data}}})
        log.info(
            "Strands Agents: %s with %s (%d images, %d tools)",
            task.split(":", 1)[0] if task.startswith("chat:") else task,
            self.name,
            sum(1 for m in media if m.kind == "image"),
            len(tools),
        )
        agent = Agent(model=self._strands_model(), tools=list(tools), callback_handler=None)
        result = agent(content, structured_output_model=output)
        reply = result.structured_output
        if not isinstance(reply, output):
            raise ModelError(f"{self.name} returned no {output.__name__} for {task}")
        return reply


@dataclass
class ModelRouter(ModelClient):
    """Primary model with retries and backoff, then an optional fallback model."""

    primary: ModelClient
    fallback: ModelClient | None = None
    retries: int = 2
    backoff_s: float = 1.0
    sleep: Callable[[float], None] = time.sleep
    _used: str = field(default="", init=False)

    def __post_init__(self) -> None:
        self.name = self.primary.name
        self._used = self.primary.name

    @property
    def used(self) -> str:
        return self._used

    def structured(
        self,
        task: str,
        prompt: str,
        output: type[T],
        media: Sequence[Media] = (),
        tools: Sequence[Any] = (),
    ) -> T:
        last: Exception | None = None
        for client in [c for c in (self.primary, self.fallback) if c is not None]:
            for attempt in range(self.retries + 1):
                try:
                    reply = client.structured(task, prompt, output, media, tools)
                    self._used = client.used
                    return reply
                except ModelUnavailable:
                    raise
                except Exception as exc:  # provider errors vary; retry, then fall back
                    last = exc
                    log.warning("%s failed on %s (attempt %d): %s", client.name, task, attempt, exc)
                    if attempt < self.retries:
                        self.sleep(self.backoff_s * 2**attempt)
        raise ModelError(f"all models failed on {task}: {last}") from last


def gemini_transcribe(
    settings: Settings, audio: bytes, mime: str, prompt: str, *, private_mode: bool
) -> SpokenSegments:
    """Speech to text with Gemini (audio understanding). Used only when TRANSCRIBE=gemini.

    Never for a private job: audio must not reach Gemini in Private mode.
    """
    if private_mode:
        raise PermissionError("Private mode must never send audio to Gemini")
    if not settings.gemini_api_key:
        raise ModelError("GEMINI_API_KEY is not set")
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.gemini_api_key)
    last: Exception | None = None
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=settings.gemini_model,
                contents=[types.Part.from_bytes(data=audio, mime_type=mime), prompt],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=SpokenSegments,
                    temperature=0.0,
                ),
            )
            return SpokenSegments.model_validate_json(response.text or "{}")
        except Exception as exc:  # network, quota and parse errors all retry the same way
            last = exc
            log.warning("Gemini transcription attempt %d failed: %s", attempt, exc)
            time.sleep(2.0 * 2**attempt)
    raise ModelError(f"Gemini transcription failed: {last}") from last


@dataclass(frozen=True)
class HeardWord:
    text: str
    start: float
    end: float
    probability: float


def _add_nvidia_dlls() -> None:
    """On Windows the CUDA libraries installed by pip must be put on the DLL search path."""
    if sys.platform != "win32":
        return
    for name in ("cublas", "cudnn"):
        try:
            spec = importlib.util.find_spec(f"nvidia.{name}")
        except ModuleNotFoundError:
            continue
        for location in (spec and spec.submodule_search_locations) or []:
            folder = Path(location) / "bin"
            if folder.is_dir():
                os.add_dll_directory(str(folder))
                os.environ["PATH"] = f"{folder}{os.pathsep}{os.environ.get('PATH', '')}"


def whisper_transcribe(settings: Settings, audio: Path, style: str) -> list[HeardWord]:
    """Speech to text with Whisper on this computer. Nothing is sent anywhere, so it is
    allowed in Private mode. The first run downloads the model."""
    _add_nvidia_dlls()
    from faster_whisper import WhisperModel

    device = settings.whisper_device
    devices = ["cuda", "cpu"] if device == "auto" else [device]
    last: Exception | None = None
    for name in devices:
        try:
            model = WhisperModel(
                settings.whisper_model,
                device=name,
                compute_type="int8_float16" if name == "cuda" else "int8",
            )
            segments, _ = model.transcribe(
                str(audio),
                language=settings.whisper_language,
                # A punctuated example makes Whisper punctuate; phrases are split on that.
                initial_prompt=style or None,
                word_timestamps=True,
                vad_filter=True,
                condition_on_previous_text=True,  # keeps the punctuation going
            )
            # `segments` is lazy: missing GPU libraries only fail while it is read.
            return [
                HeardWord(w.word.strip(), w.start, w.end, w.probability)
                for segment in segments
                for w in segment.words or []
                if w.word.strip()
            ]
        except Exception as exc:  # CUDA and download errors vary; try the next device
            last = exc
            log.warning("Whisper failed on %s: %s", name, exc)
    raise ModelError(f"Whisper transcription failed: {last}") from last


def get_model(settings: Settings, *, private_mode: bool) -> ModelClient:
    """Build the model for one job. Private mode never builds a Gemini client."""
    client: ModelClient
    if settings.model == "offline":
        client = OfflineModel()
    elif settings.model == "replay":
        client = ReplayModel(Path(settings.replay_dir))
    elif private_mode or settings.model == "nova":
        client = ModelRouter(StrandsModel("nova", settings, private_mode=private_mode))
    else:
        client = ModelRouter(
            StrandsModel("gemini", settings, private_mode=False),
            fallback=StrandsModel("nova", settings, private_mode=False)
            if settings.nova_fallback
            else None,
        )
    if settings.record_dir:
        client = RecordingModel(client, Path(settings.record_dir))
    return client


def dump_for_prompt(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=1, default=str)
