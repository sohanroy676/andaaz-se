import time
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import pytest
from fastapi.testclient import TestClient
from helpers import FakeModel

from andaaz.api import create_app
from andaaz.db import LocalStore
from andaaz.pipeline.runner import Pipeline
from andaaz.settings import Settings
from andaaz.storage import LocalStorage


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    settings = Settings(var_dir=tmp_path)
    storage = LocalStorage(tmp_path / "storage", "http://testserver")
    store = LocalStore(tmp_path / "db")
    pipeline = Pipeline(settings, storage, store, model_factory=lambda s, private_mode: FakeModel())
    return TestClient(create_app(settings, storage, store, pipeline))


def path_of(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.path}?{parts.query}"


def wait_done(client: TestClient, job_id: str) -> dict[str, Any]:
    for _ in range(600):
        job = client.get(f"/api/jobs/{job_id}").json()
        if job["status"] in ("needs_review", "ready", "error"):
            return job  # type: ignore[no-any-return]
        time.sleep(0.2)
    raise AssertionError("job did not finish")


def test_health(client: TestClient) -> None:
    assert client.get("/api/health").json()["model"] == "offline"


@pytest.mark.parametrize(
    ("body", "code"),
    [
        ({"consent": False}, 400),
        ({"consent": True, "filename": "x.exe"}, 400),
        ({"consent": True, "content_type": "text/html"}, 400),
        ({"consent": True, "size_bytes": 2 * 1024**3}, 413),
        ({"consent": True, "servings": 0}, 422),
    ],
)
def test_job_creation_is_validated(client: TestClient, body: dict[str, Any], code: int) -> None:
    assert client.post("/api/jobs", json=body).status_code == code


def test_upload_needs_a_valid_signature(client: TestClient) -> None:
    created = client.post("/api/jobs", json={"consent": True}).json()
    url = path_of(created["upload"]["url"])
    assert client.put(url, content=b"x", headers={"Content-Type": "text/plain"}).status_code == 403
    assert (
        client.put(
            url.replace("sig=", "sig=0"), content=b"x", headers={"Content-Type": "video/mp4"}
        ).status_code
        == 403
    )
    assert client.post(f"/api/jobs/{created['job']['job_id']}/start").status_code == 400


def test_unknown_ids_are_404(client: TestClient) -> None:
    assert client.get("/api/jobs/nope").status_code == 404
    assert client.get("/api/recipes/../../etc").status_code == 404
    assert client.get("/api/media/raw/x.mp4?expires=1&sig=x").status_code == 403


def test_full_flow(client: TestClient, demo_files: tuple[Path, Path]) -> None:
    video, transcript = demo_files
    created = client.post(
        "/api/jobs",
        json={
            "consent": True,
            "filename": "halwa.mp4",
            "content_type": "video/mp4",
            "dish": "Gajar ka halwa",
        },
    ).json()
    job_id = created["job"]["job_id"]
    up = client.put(
        path_of(created["upload"]["url"]),
        content=video.read_bytes(),
        headers=created["upload"]["headers"],
    )
    assert up.status_code == 200
    assert (
        client.post(f"/api/jobs/{job_id}/transcript", content=transcript.read_bytes()).status_code
        == 200
    )
    assert client.post(f"/api/jobs/{job_id}/start").status_code == 200
    job = wait_done(client, job_id)
    assert job["status"] == "needs_review", job

    recipe = client.get(f"/api/recipes/{job_id}").json()
    assert recipe["title"] == "Gajar ka halwa" and recipe["video_url"]
    clip = client.get(path_of(recipe["steps"][0]["clip"]))
    assert clip.status_code == 200 and clip.headers["content-type"] == "video/mp4"

    said = client.get(f"/api/recipes/{job_id}/transcript").json()
    assert len(said) > 5 and said[0]["start"] < said[-1]["start"]
    assert all(" ".join(w["text"] for w in p["words"]) == p["text"] for p in said)

    q = recipe["questions"][0]
    answered = client.post(
        f"/api/recipes/{job_id}/answers",
        json={"answers": [{"question_id": q["id"], "choice": "right"}]},
    )
    assert answered.status_code == 200
    assert next(x for x in answered.json()["questions"] if x["id"] == q["id"])["answer"] == "right"
    bad = client.post(
        f"/api/recipes/{job_id}/answers",
        json={"answers": [{"question_id": "nope", "choice": "right"}]},
    )
    assert bad.status_code == 400

    chat = client.post(
        f"/api/recipes/{job_id}/chat", json={"question": "kaise pata chalega?", "step": 2}
    ).json()
    assert chat["answer"] and chat["grounded"] is False

    listed = client.get("/api/recipes").json()
    assert listed[0]["id"] == job_id

    workdir = client.app.state.pipeline.workdir(job_id)  # type: ignore[attr-defined]
    assert workdir.is_dir()
    deleted = client.delete(f"/api/jobs/{job_id}").json()
    assert deleted["files_removed"] > 5
    assert not workdir.exists(), "no copy of the video may stay on disk"
    assert client.get(f"/api/recipes/{job_id}").status_code == 404
    assert client.get(f"/api/recipes/{job_id}/transcript").status_code == 404


def test_demo_endpoint(client: TestClient) -> None:
    job_id = client.post("/api/demo").json()["job"]["job_id"]
    assert wait_done(client, job_id)["status"] in ("needs_review", "ready")


def test_private_mode_is_refused_without_bedrock(client: TestClient) -> None:
    assert client.get("/api/health").json()["private_mode"] is False
    body = {"consent": True, "private_mode": True}
    assert client.post("/api/jobs", json=body).status_code == 400
    assert client.post("/api/demo?private_mode=true").status_code == 400
    assert Settings(model="gemini", nova_fallback=True).private_mode_available
