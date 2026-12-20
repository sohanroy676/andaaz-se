"""Runtime settings, read from the environment and `.env`.

Every real integration is switched on from here. The defaults run fully offline
(local disk, local JSON store, fixture transcript, no model), so a fresh clone and
the test suite need no keys.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ModelName = Literal["gemini", "nova", "offline", "replay"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"), env_file_encoding="utf-8", extra="ignore"
    )

    aws_region: str = "us-east-1"
    s3_bucket: str = ""
    ddb_jobs_table: str = "andaaz-jobs"
    ddb_recipes_table: str = "andaaz-recipes"

    # Which backend each integration uses.
    storage: Literal["local", "s3"] = "local"
    db: Literal["local", "dynamodb"] = "local"
    transcribe: Literal["aws", "gemini", "whisper", "fixture"] = "fixture"
    model: ModelName = "offline"

    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    bedrock_model_id: str = "us.amazon.nova-2-lite-v1:0"
    # Try Bedrock when Gemini fails. Off by default: it uses AWS credits or money.
    nova_fallback: bool = False
    # TRANSCRIBE=whisper runs on this computer: free, no quota, audio stays here.
    whisper_model: str = "large-v3"
    whisper_device: Literal["auto", "cuda", "cpu"] = "auto"
    whisper_language: Literal["hi", "en"] = "hi"
    transcribe_vocab_hi: str = ""
    transcribe_vocab_en: str = ""
    # Recorded model replies for MODEL=replay (offline demo) and RECORD_DIR to save new ones.
    replay_dir: str = ""
    record_dir: str = ""
    # Transcript used when TRANSCRIBE=fixture and the job has no transcript of its own.
    transcript_fixture: str = ""

    max_vision_calls: int = 12
    max_video_minutes: int = 15
    max_upload_bytes: int = 1024 * 1024 * 1024
    var_dir: Path = Path("var")
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )
    # Empty: local media links are relative, so they work on any host name or port.
    public_base_url: str = ""

    @property
    def private_mode_available(self) -> bool:
        """Private mode needs Amazon Bedrock, so offer it only when Bedrock is in use."""
        return self.model == "nova" or self.nova_fallback


@lru_cache
def get_settings() -> Settings:
    return Settings()
