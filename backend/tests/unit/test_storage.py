import time
from pathlib import Path

import pytest

from andaaz.db import LocalStore
from andaaz.schemas import Job, JobMeta, Recipe
from andaaz.storage import LocalStorage, check_key


@pytest.mark.parametrize("key", ["../etc/passwd", "raw/../../x", "/abs", "a//b", "", "raw/x y.mp4"])
def test_bad_keys_are_rejected(key: str) -> None:
    with pytest.raises(ValueError):
        check_key(key)


def test_signed_urls(tmp_path: Path) -> None:
    s = LocalStorage(tmp_path, "http://api")
    put = s.presign_put("raw/j1.mp4", "video/mp4")
    assert put["url"].startswith("http://api/api/upload/raw/j1.mp4?")
    exp = int(time.time()) + 60
    sig = s.sign("PUT", "raw/j1.mp4", exp, "video/mp4")
    assert s.verify("PUT", "raw/j1.mp4", exp, sig, "video/mp4")
    assert not s.verify("PUT", "raw/j1.mp4", exp, sig, "text/html")
    assert not s.verify("GET", "raw/j1.mp4", exp, sig)
    assert not s.verify("PUT", "raw/j1.mp4", int(time.time()) - 1, sig, "video/mp4")


def test_delete_prefix(tmp_path: Path) -> None:
    s = LocalStorage(tmp_path, "http://api")
    s.put_bytes("work/j1/a.json", b"{}")
    s.put_bytes("work/j1/b.json", b"{}")
    assert s.delete_prefix("work/j1/") == 2 and not s.exists("work/j1/a.json")


def test_local_store_roundtrip(tmp_path: Path) -> None:
    db = LocalStore(tmp_path)
    job = Job(job_id="j1", created="now", video_key="raw/j1.mp4", meta=JobMeta())
    db.put_job(job)
    assert db.get_job("j1") == job
    db.put_recipe(Recipe(id="j1", title="Halwa"))
    assert [r.title for r in db.list_recipes()] == ["Halwa"]
    db.delete("j1", "j1")
    assert db.get_job("j1") is None and db.get_recipe("j1") is None
