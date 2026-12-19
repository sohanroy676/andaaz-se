"""Model routing, including the privacy rule: Private mode never reaches Gemini."""

from pathlib import Path
from typing import Any

import pytest
from helpers import FakeModel

from andaaz import models
from andaaz.models import ModelError, ModelRouter, ModelUnavailable, RecordingModel, ReplayModel
from andaaz.schemas import ChatReply
from andaaz.settings import Settings


def test_private_mode_never_builds_gemini(monkeypatch: pytest.MonkeyPatch) -> None:
    built: list[str] = []
    real_init = models.StrandsModel.__init__

    def spy(
        self: models.StrandsModel, provider: Any, settings: Settings, *, private_mode: bool
    ) -> None:
        built.append(provider)
        real_init(self, provider, settings, private_mode=private_mode)

    monkeypatch.setattr(models.StrandsModel, "__init__", spy)
    settings = Settings(model="gemini", gemini_api_key="test-not-a-key")
    models.get_model(settings, private_mode=True)
    assert built == ["nova"]
    built.clear()
    models.get_model(settings, private_mode=False)
    assert built == ["gemini", "nova"]


def test_gemini_client_refuses_private_jobs() -> None:
    with pytest.raises(PermissionError):
        models.StrandsModel("gemini", Settings(gemini_api_key="x"), private_mode=True)


def test_gemini_without_key_is_an_error() -> None:
    with pytest.raises(ModelError):
        models.StrandsModel("gemini", Settings(gemini_api_key=""), private_mode=False)


def test_offline_raises_unavailable() -> None:
    with pytest.raises(ModelUnavailable):
        models.get_model(Settings(model="offline"), private_mode=False).structured(
            "x", "p", ChatReply
        )


def test_router_retries_then_falls_back() -> None:
    sleeps: list[float] = []
    primary = FakeModel({"chat": ModelError("429")}, name="gemini")
    fallback = FakeModel({"chat": {"answer": "ok"}}, name="nova")
    router = ModelRouter(primary, fallback, retries=2, sleep=sleeps.append)
    assert router.structured("chat", "p", ChatReply).answer == "ok"
    assert len(primary.calls) == 3 and sleeps == [1.0, 2.0]
    assert router.used == "nova"


def test_router_raises_when_all_fail() -> None:
    router = ModelRouter(FakeModel({"x": RuntimeError("boom")}), retries=0, sleep=lambda s: None)
    with pytest.raises(ModelError):
        router.structured("x", "p", ChatReply)


def test_record_then_replay(tmp_path: Path) -> None:
    rec = RecordingModel(FakeModel({"vision:step1": {"answer": "hi"}}), tmp_path)
    rec.structured("vision:step1", "p", ChatReply)
    assert (tmp_path / "vision_step1.json").exists()
    assert ReplayModel(tmp_path).structured("vision:step1", "p", ChatReply).answer == "hi"
    with pytest.raises(ModelUnavailable):
        ReplayModel(tmp_path).structured("vision:step2", "p", ChatReply)
