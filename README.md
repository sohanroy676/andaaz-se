# Andaaz Se

**Dadi ka andaaz, ab har kisi ke liye.** Upload a phone video of someone cooking while they talk (Hindi, English or both) and get a recipe a first-timer can follow. Vague phrases like "thoda sa ghee" or "jab tak rang badal jaaye" are matched to the exact moment in the video that shows them, so the recipe says how much and what it should look like.

Built for the WeMakeDevs AWS Winter hackathon (idea: "Andaaz Se"). Status: scaffold, no application code yet; see [ROADMAP.md](ROADMAP.md).

## What it does
- **Honest amounts.** "Thoda sa" becomes a range (for example 30 to 45 ml) with the cook's own words, a frame from the video and a badge: said, seen or inferred. No fake precision.
- **Look-for clips.** Every step has a looping clip of the finished state and a Start to Done picture pair, even when "until golden brown" was said minutes before it happened.
- **Ask Dadi.** Anything uncertain becomes one of at most six short questions, each with the video frame. Answer by tap, text or voice and the recipe updates.
- **Cook mode.** One step at a time with timers, read-aloud and Hindi or English text.

It is not a nutrition tool, a live-cooking assistant or a public recipe site. It works on videos made with the cook's consent.

## How it works
```
video → S3 → ffmpeg clean-up → Amazon Transcribe (en-IN + hi-IN, word timestamps)
      → utterance labels → step timeline → evidence frames per cue type
      → vision per step (Gemini Flash, or Nova in Private mode) → Strands recipe agent
      → validator → clips → DynamoDB → web app (Ask Dadi, recipe card, cook mode)
```
Why the evidence step matters: the frame to look at is not the one at the spoken word. The pipeline picks frames by cue type and searches "until" cues through the end of the step. Details: [docs/design.md](docs/design.md); prior art and gaps: [docs/research.md](docs/research.md).

## Stack
Python 3.12 + FastAPI + Strands Agents on the backend; React + Vite + TypeScript on the frontend. AWS: S3, Transcribe, DynamoDB, Amplify, Bedrock (Nova). Gemini Flash free tier for vision by default. ffmpeg for media. Everything runs on free tiers and AWS credits.

## Quick start
Not runnable yet. These commands arrive with milestone 0.1.0:
```bash
cp .env.example .env             # fill in keys; never commit .env
cd backend && uv sync && uv run uvicorn andaaz.api:app --reload
cd frontend && npm ci && npm run dev
```
You need ffmpeg installed, an AWS account (us-east-1) with credentials configured, and a Gemini API key.

## Repo map
| Path | What |
| --- | --- |
| `backend/andaaz/` | API, model routing, pipeline stages, prompts, lexicons |
| `frontend/` | Web app |
| `eval/` | One-shot baseline vs. Andaaz Se, mini-eval numbers |
| `docs/` | Design, research, decision records (`docs/adr/`) |
| `memory-bank/` | Project memory for AI coding tools: brief, current state, architecture |
| `.claude/`, `AGENTS.md`, `CLAUDE.md` | Rules and commands for Claude Code and other AI tools |
| `samples/` | Local consented test videos (gitignored) |

## Contributing
Branch from `main` (`feat/`, `fix/`, `chore/`, `docs/`), use Conventional Commits, keep tests and CI green. AI tools used are listed in [AI_TOOLS.md](AI_TOOLS.md). Read [AGENTS.md](AGENTS.md) for the hard rules before changing the pipeline.
