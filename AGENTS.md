# AGENTS.md
Andaaz Se turns a home video of someone cooking and talking (Hinglish) into a recipe a first-timer can follow. Vague amounts like "thoda sa" and "jab tak" are resolved against the right moment in the video. Built for the WeMakeDevs AWS Winter hackathon; submission deadline Sun 20 Dec 2026, 23:59 IST.

Stack: Python 3.12, uv, FastAPI, boto3, Strands Agents, Pydantic 2, ffmpeg; React + Vite + TypeScript + Tailwind; AWS (S3, Transcribe, DynamoDB, Amplify, Bedrock Nova) plus Gemini Flash free tier.

Commands (backend): `cd backend && uv sync` · `uv run pytest` · `uv run ruff check . && uv run ruff format --check .` · `uv run mypy andaaz` · `uv run uvicorn andaaz.api:app --reload`
Commands (frontend): `cd frontend && npm ci` · `npm run dev` · `npm run lint` · `npm run build`

Hard rules:
- Every quantity carries a range, a provenance (`said|seen|inferred|user`), an evidence timestamp and a confidence. Confidence below 0.6 becomes an Ask Dadi question, never a guess.
- Evidence frames come from `pipeline/windows.py`, chosen by cue type. Never use a fixed window around the trigger word; "until" cues are searched through the end of the step.
- Model calls go only through `andaaz/models.py`. `MODEL=gemini|nova`. Private mode must never send audio, video or frames to Gemini.
- Deterministic stages (ingest, moments, windows, validate, clips) contain no LLM calls. Prompts live in `andaaz/prompts/`, lexicons in `andaaz/lexicon/`.
- Secrets only in `.env`. The S3 bucket stays private; media is served by presigned URLs. Never commit videos or transcripts of real people.
- Hackathon rules: only work done after 17 Dec counts; credit third-party code in `CREDITS.md`; list AI tools in `AI_TOOLS.md`; the demo video must show AWS in use.

Workflow: short-lived branches named `feat/`, `fix/`, `chore/` or `docs/` (never `claude/...`); Conventional Commits; tests must pass before merging to `main`; keep `main` runnable. Details in `.claude/rules/` (readable by any tool) and `memory-bank/`. Full design: `docs/design.md`.
