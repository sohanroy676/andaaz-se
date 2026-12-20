"""Stage 1, ingest (deterministic, no model calls).

ffmpeg makes a constant-frame-rate 720p copy (phone videos are often variable frame rate,
which makes frame times drift from audio), a denoised 16 kHz mono WAV, scene changes and
per-frame sharpness and motion scores. Recording cuts are scene changes that coincide with
a jump in audio level.
"""

from __future__ import annotations

import json
import re
import subprocess
import wave
from pathlib import Path

import numpy as np
import numpy.typing as npt

from andaaz.schemas import FrameStat, MediaInfo

STAT_FPS = 2
STAT_W, STAT_H = 160, 90
SCENE_THRESHOLD = 0.3
CUT_SCENE_THRESHOLD = 0.5
CUT_AUDIO_RATIO = 4.0


class IngestError(Exception):
    pass


def run_ffmpeg(args: list[str], *, capture_stdout: bool = False, cwd: Path | None = None) -> bytes:
    """Run ffmpeg with an argument list (never a shell string)."""
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error", *args],
        capture_output=True,
        check=False,
        cwd=cwd,
    )
    if proc.returncode != 0:
        tail = proc.stderr.decode("utf-8", "replace")[-400:]
        raise IngestError(f"ffmpeg failed: {tail}")
    return proc.stdout if capture_stdout else b""


def probe(path: Path) -> dict[str, object]:
    proc = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration:stream=codec_type,avg_frame_rate",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise IngestError("Not a readable video file")
    data = json.loads(proc.stdout or b"{}")
    streams = data.get("streams", [])
    duration = float(data.get("format", {}).get("duration", 0) or 0)
    has_video = any(s.get("codec_type") == "video" for s in streams)
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    return {"duration": duration, "has_video": has_video, "has_audio": has_audio}


def laplacian_variance(frame: npt.NDArray[np.float64]) -> float:
    lap = (
        -4 * frame[1:-1, 1:-1]
        + frame[:-2, 1:-1]
        + frame[2:, 1:-1]
        + frame[1:-1, :-2]
        + frame[1:-1, 2:]
    )
    return float(lap.var())


def frame_stats(video: Path) -> list[FrameStat]:
    raw = run_ffmpeg(
        [
            "-i",
            str(video),
            "-vf",
            f"fps={STAT_FPS},scale={STAT_W}:{STAT_H},format=gray",
            "-f",
            "rawvideo",
            "-",
        ],
        capture_stdout=True,
    )
    size = STAT_W * STAT_H
    count = len(raw) // size
    frames = np.frombuffer(raw[: count * size], dtype=np.uint8).reshape(count, STAT_H, STAT_W)
    stats: list[FrameStat] = []
    # Motion is measured in the centre, where the pan usually is.
    y0, y1, x0, x1 = STAT_H // 5, STAT_H * 4 // 5, STAT_W // 5, STAT_W * 4 // 5
    prev: npt.NDArray[np.float64] | None = None
    for i in range(count):
        f = frames[i].astype(np.float64)
        centre = f[y0:y1, x0:x1]
        motion = float(np.abs(centre - prev).mean()) if prev is not None else 0.0
        stats.append(
            FrameStat(t=round(i / STAT_FPS, 2), sharpness=laplacian_variance(f), motion=motion)
        )
        prev = centre
    return stats


def scene_changes(video: Path, workdir: Path) -> list[tuple[float, float]]:
    """(time, scene score) for every frame whose scene score is above the threshold."""
    meta = workdir / "scenes.txt"
    # ffmpeg reads ":" in a filter option as a separator, so a Windows drive path cannot be
    # passed to the filter: run inside the work folder and give it the bare file name.
    run_ffmpeg(
        [
            "-i",
            str(video.resolve()),
            "-an",
            "-vf",
            f"select='gt(scene,{SCENE_THRESHOLD})',metadata=print:file={meta.name}",
            "-f",
            "null",
            "-",
        ],
        cwd=workdir,
    )
    return parse_scene_metadata(meta.read_text("utf-8") if meta.exists() else "")


def parse_scene_metadata(text: str) -> list[tuple[float, float]]:
    found: list[tuple[float, float]] = []
    t: float | None = None
    for line in text.splitlines():
        m = re.search(r"pts_time:([\d.]+)", line)
        if m:
            t = float(m.group(1))
            continue
        m = re.search(r"lavfi\.scene_score=([\d.]+)", line)
        if m and t is not None:
            found.append((round(t, 2), float(m.group(1))))
            t = None
    return found


def audio_rms(wav_path: Path, window_s: float = 0.25) -> list[float]:
    with wave.open(str(wav_path), "rb") as w:
        rate = w.getframerate()
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64)
    step = max(1, int(rate * window_s))
    n = len(data) // step
    if n == 0:
        return []
    blocks = data[: n * step].reshape(n, step)
    return [float(x) for x in np.sqrt((blocks**2).mean(axis=1))]


def find_cuts(
    scenes: list[tuple[float, float]], rms: list[float], window_s: float = 0.25
) -> list[float]:
    """A cut is a strong scene change with an audio level jump (or silence) at the same time."""
    cuts: list[float] = []
    span = int(0.5 / window_s)
    for t, score in scenes:
        if score < CUT_SCENE_THRESHOLD:
            continue
        i = int(t / window_s)
        before = rms[max(0, i - span) : i]
        after = rms[i : i + span]
        if not before or not after:
            continue
        b = float(np.mean(before)) + 1.0
        a = float(np.mean(after)) + 1.0
        if max(a / b, b / a) >= CUT_AUDIO_RATIO:
            cuts.append(t)
    return cuts


def ingest(src: Path, workdir: Path, *, max_minutes: int) -> MediaInfo:
    workdir.mkdir(parents=True, exist_ok=True)
    info = probe(src)
    duration = float(info["duration"])  # type: ignore[arg-type]
    if not info["has_video"]:
        raise IngestError("The file has no video track")
    if not info["has_audio"]:
        raise IngestError("The video has no sound; the cook's voice is needed")
    if duration > max_minutes * 60:
        raise IngestError(f"Video is {duration / 60:.1f} min; the limit is {max_minutes} min")
    video = workdir / "video.mp4"
    audio = workdir / "audio.wav"
    run_ffmpeg(
        [
            "-y",
            "-i",
            str(src),
            "-vf",
            "scale=-2:'min(720,ih)'",
            "-fps_mode",
            "cfr",
            "-r",
            "24",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "26",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "96k",
            "-movflags",
            "+faststart",
            str(video),
        ]
    )
    run_ffmpeg(
        [
            "-y",
            "-i",
            str(src),
            "-vn",
            "-af",
            "highpass=f=80,afftdn,loudnorm",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            str(audio),
        ]
    )
    scenes = scene_changes(video, workdir)
    cuts = find_cuts(scenes, audio_rms(audio))
    return MediaInfo(
        duration=round(duration, 2),
        fps=24.0,
        video_path=str(video),
        audio_path=str(audio),
        scene_changes=[t for t, _ in scenes],
        cuts=cuts,
        frame_stats=frame_stats(video),
    )
