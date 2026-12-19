"""A synthetic demo: a generated test video (coloured frames, a tone, one recording cut) and a
scripted Hinglish transcript in Amazon Transcribe's output format.

It contains no real person. It exists so the whole pipeline, the API and the web app can be
run and tested end to end without AWS keys, a Gemini key or a real cooking video.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

DEMO_DURATION = 185.0
CUT_AT = 75.0

# (start seconds, speaker, language, text). spk_0 is the cook, spk_1 the person filming.
SCRIPT: list[tuple[float, str, str, str]] = [
    (2.0, "spk_0", "hi-IN", "Aaj hum gajar ka halwa banayenge."),
    (6.0, "spk_0", "hi-IN", "Pehle kadhai garam karo, dheemi aanch pe."),
    (12.0, "spk_0", "hi-IN", "Ab thoda sa ghee daalo."),
    (17.0, "spk_1", "hi-IN", "Kitna ghee?"),
    (19.5, "spk_0", "hi-IN", "Bas itna."),
    (30.0, "spk_0", "hi-IN", "Ab kaddukas ki hui gajar daal do, ek kilo."),
    (36.0, "spk_0", "hi-IN", "Isko chalate raho jab tak gajar ka rang gehra na ho jaaye."),
    (50.0, "spk_0", "hi-IN", "Dhyan rakhna, neeche lagni nahi chahiye."),
    (62.0, "spk_0", "hi-IN", "Iski khushboo badal jaayegi."),
    (80.0, "spk_0", "hi-IN", "Dekho ab, ho gaya."),
    (90.0, "spk_0", "hi-IN", "Ab doodh daalo, aadha litre."),
    (96.0, "spk_0", "hi-IN", "Jab tak doodh sookh na jaaye, pakate raho."),
    (102.0, "spk_0", "hi-IN", "Lagbhag das minute lagenge."),
    (125.0, "spk_1", "hi-IN", "Cheeni kab daalni hai?"),
    (128.0, "spk_0", "hi-IN", "Doodh sookhne ke baad."),
    (140.0, "spk_0", "hi-IN", "Ab cheeni daalo, ek katori."),
    (146.0, "spk_0", "hi-IN", "Aur chaar elaichi kut ke daal do."),
    (155.0, "spk_0", "hi-IN", "Thoda sa khoya bhi daal do."),
    (165.0, "spk_0", "hi-IN", "Ab bhuno jab tak ghee kinare pe na aa jaaye."),
    (178.0, "spk_0", "hi-IN", "Bas, halwa tayyar hai."),
]

# Colour of the "pan" over time; it darkens as the halwa cooks, with a hard cut at CUT_AT.
SEGMENTS: list[tuple[float, float, str]] = [
    (0, 30, "0x3a3a3a"),
    (30, 50, "0xe8731c"),
    (50, CUT_AT, "0xd0601a"),
    (CUT_AT, 90, "0x6b2e12"),
    (90, 140, "0xd9b48a"),
    (140, 165, "0xb87040"),
    (165, DEMO_DURATION, "0x8a4a22"),
]


def demo_transcript() -> dict[str, Any]:
    """Words spaced 0.35 s apart, in Transcribe's JSON shape (items, speaker labels, languages)."""
    items: list[dict[str, Any]] = []
    for start, speaker, lang, text in SCRIPT:
        t = start
        for raw in text.split():
            word = raw.rstrip(".,?!")
            punct = raw[len(word) :]
            items.append(
                {
                    "type": "pronunciation",
                    "start_time": f"{t:.2f}",
                    "end_time": f"{t + 0.3:.2f}",
                    "speaker_label": speaker,
                    "language_code": lang,
                    "alternatives": [{"content": word, "confidence": "0.93"}],
                }
            )
            for p in punct:
                items.append(
                    {"type": "punctuation", "alternatives": [{"content": p, "confidence": "0.0"}]}
                )
            t += 0.35
    return {
        "jobName": "andaaz-demo",
        "results": {
            "language_identification": [
                {"code": "hi-IN", "score": "0.81"},
                {"code": "en-IN", "score": "0.19"},
            ],
            "language_code": "hi-IN",
            "items": items,
        },
    }


def write_demo_transcript(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(demo_transcript(), ensure_ascii=False, indent=1), "utf-8")
    return path


def make_demo_video(path: Path, duration: float = DEMO_DURATION) -> Path:
    """A 640x360 test video: colour segments, a moving "spoon" box, a quiet tone that gets
    louder at the recording cut."""
    path.parent.mkdir(parents=True, exist_ok=True)
    inputs: list[str] = []
    for start, end, colour in SEGMENTS:
        if start >= duration:
            break
        seg = min(end, duration) - start
        inputs += ["-f", "lavfi", "-i", f"color=c={colour}:s=640x360:r=24:d={seg:.2f}"]
    n = len(inputs) // 4
    concat = "".join(f"[{i}:v]" for i in range(n)) + f"concat=n={n}:v=1:a=0[bg]"
    spoon = (
        "[bg]drawbox=x='260+120*sin(t*1.3)':y='150+40*cos(t*0.9)'"
        ":w=60:h=24:color=0xeeeeee@0.9:t=fill[v]"
    )
    audio = f"sine=f=220:d={duration:.2f},volume='if(lt(t,{CUT_AT}),0.05,0.5)':eval=frame[a]"
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        *inputs,
        "-filter_complex",
        f"{concat};{spoon};{audio}",
        "-map",
        "[v]",
        "-map",
        "[a]",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "30",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-t",
        f"{duration:.2f}",
        str(path),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return path
