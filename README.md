# Andaaz Se

**Dadi ka andaaz, ab har kisi ke liye.** Upload a phone video of someone cooking while they talk (Hindi, English or both) and get a recipe a first-timer can follow. Vague phrases like "thoda sa ghee" or "jab tak rang badal jaaye" are matched to the exact moment in the video that shows them, so the recipe says how much and what it should look like.

Built for the WeMakeDevs AWS Winter hackathon (idea: "Andaaz Se"). Status: feature complete (v1.0.0 candidate); see [ROADMAP.md](ROADMAP.md) and [WRITEUP.md](WRITEUP.md).

## What it does
- **Honest amounts.** "Thoda sa" becomes a range (for example 30 to 45 ml) with the cook's own words, a frame from the video and a badge: said, seen or inferred. No fake precision.
- **Look-for clips.** Every step has a looping clip of the finished state and a Start to Done picture pair, even when "until golden brown" was said minutes before it happened.
- **Ask Dadi.** Anything uncertain becomes one of at most six short questions, each with the video frame. Answer by tap or text and the recipe updates.
- **Watch and follow.** The recipe sits beside the video: what is being said lights up word by word and the current step follows along.
- **Cook mode.** One step at a time with timers, read-aloud and Hindi or English text.

It is not a nutrition tool, a live-cooking assistant or a public recipe site. It works on videos made with the cook's consent.

## How it works
```
video → ffmpeg clean-up → Whisper (local, word timestamps)
      → utterance labels (Strands Agents) → step timeline → evidence frames per cue type
      → vision per step (Strands Agents) → Strands recipe agent with tools
      → validator → clips → web app (Ask Dadi, recipe card, cook mode)
```
Why the evidence step matters: the frame to look at is not the one at the spoken word. The pipeline picks frames by cue type and searches "until" cues through the end of the step. Details: [docs/design.md](docs/design.md); prior art and gaps: [docs/research.md](docs/research.md).

## Where AWS fits
Every language and vision model call in the pipeline runs through **[Strands Agents](https://github.com/strands-agents/sdk-python), AWS's open-source agent framework**: sentence labelling, watching each step's frames, the recipe agent with its three tools, and cook-mode help. See `backend/andaaz/models.py` and `backend/andaaz/pipeline/agent.py`. 
With `STORAGE=s3` and `DB=dynamodb`, media goes to a private **Amazon S3** bucket (presigned URLs only) and jobs and recipes to **Amazon DynamoDB**, both created by the CloudFormation template `backend/template.yaml` with a $5 budget alert. The submitted build ran this way. No AWS account is needed for the offline demo or a fully local run.

## Stack
Python 3.12 + FastAPI + Strands Agents on the backend; React + Vite + TypeScript on the frontend. Whisper (on your computer) for speech, the Gemini free tier as the model behind Strands, ffmpeg for media, S3 and DynamoDB (or local files) for storage. Each backend is switched in `.env`; Transcribe and Bedrock are optional and were not used for the submission.

## Quick start
Needs Python 3.12+, [uv](https://docs.astral.sh/uv/), Node 22 and ffmpeg. No keys needed for the offline demo.

```bash
# Backend (offline by default: local storage, fixture transcript, no model)
cd backend && uv sync
uv run python -m andaaz.cli demo          # synthetic demo video through the whole pipeline
uv run uvicorn andaaz.api:app --reload    # API on :8000 (also serves frontend/dist if built)

# Frontend
cd frontend && npm ci && npm run dev      # http://localhost:5173, then "Try the demo video"
```

To run on your own videos with Whisper and Gemini (no AWS account), follow [docs/NO_AWS_DEMO_GUIDE.md](docs/NO_AWS_DEMO_GUIDE.md). Demo recording: [docs/DEMO_RUN_GUIDE.md](docs/DEMO_RUN_GUIDE.md), Run 3. AWS setup (S3, DynamoDB; optionally Transcribe and Bedrock): [docs/SETUP_GUIDE.md](docs/SETUP_GUIDE.md).

Process your own video from the command line:
```bash
uv run python -m andaaz.cli run ../samples/halwa.mp4 --dish "Gajar ka halwa" --cook Dadi --servings 4
uv run python -m andaaz.cli answer <recipe_id> qty-ghee right
```

Tests: `cd backend && uv run pytest` (about 2 minutes, never calls a real service) and `cd frontend && npm test`.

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
