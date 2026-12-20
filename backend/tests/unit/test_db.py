import threading
from pathlib import Path

from andaaz.db import LocalStore
from andaaz.schemas import Job, JobMeta


def test_a_job_can_be_read_while_it_is_being_written(tmp_path: Path) -> None:
    """The web app polls a running job; on Windows that used to make the write fail."""
    store = LocalStore(tmp_path)
    job = Job(job_id="abc", created="x", video_key="raw/abc.mp4", meta=JobMeta())
    store.put_job(job)
    stop = threading.Event()

    def poll() -> None:
        while not stop.is_set():
            assert store.get_job("abc") is not None

    readers = [threading.Thread(target=poll) for _ in range(4)]
    for r in readers:
        r.start()
    try:
        for _ in range(300):
            store.put_job(job)
    finally:
        stop.set()
        for r in readers:
            r.join()
