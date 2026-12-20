# Progress

## Done
- Repo scaffold: `.claude/`, `.github/` (CI, dependabot, PR template), `docs/`, `memory-bank/`, CLAUDE.md, AGENTS.md, README, ROADMAP, `.gitignore`, `.env.example` — 2026-12-19
- Solution design rev 3 after two critique rounds (`docs/design.md`) — 2026-12-19
- Landscape and problem research (`docs/research.md`) — 2026-12-19
- Backend (0.1.0 + 0.2.0) — 2026-12-19: `backend/andaaz/` settings, schemas, models (Strands; offline/replay/gemini/nova; Private mode never builds Gemini), storage (local HMAC-signed or S3 presigned), db (local JSON or DynamoDB), pipeline stages ingest, transcribe, utterances, timeline, windows, vision, agent (deterministic amounts + LLM wording, ADR 0004), validate, clips, revise (Ask Dadi), runner (stage outputs in `work/{job}/`, resumable), API (`api.py`), CLI (`cli.py`: run, demo, answer, baseline, score), synthetic demo (`demo/`)
- Frontend — 2026-12-19: Vite + React 19 + Tailwind 4; Home/upload with consent and Private mode, Processing with retry, Ask Dadi, recipe card (badges, ranges, tap-to-jump, Start/Done + clip, Meanwhile, scaler with spice warning, Hindi toggle), cook mode (timer, read-aloud, grounded chat), cookbook, WhatsApp share, delete. Checked in Chromium on the demo flow.
- 0.3.0/1.0.0 files — 2026-12-19: `evaluation.py` + `eval/` (baseline vs ours, mini-eval from labels), `backend/template.yaml` (bucket, tables, $5 budget), `amplify.yml`, `docs/SETUP_GUIDE.md` and `docs/DEMO_RUN_GUIDE.md`, WRITEUP, CREDITS, AI_TOOLS, LICENSE (MIT)
- Tests: backend 109 (unit, pipeline on generated video, API, privacy), frontend 9 component tests; ruff, mypy strict, oxlint, build all pass

- 2026-12-20: `docs/SETUP_GUIDE.md`, `docs/DEMO_RUN_GUIDE.md`, `docs/NO_AWS_DEMO_GUIDE.md`; `TRANSCRIBE=gemini` (segment-level Gemini speech to text for runs without AWS; refused in Private mode)

- 2026-12-20: local no-AWS run: `TRANSCRIBE=whisper` (faster-whisper), Bedrock fallback off unless `NOVA_FALLBACK=true`, default Gemini model `gemini-3.5-flash-lite`, Windows path, upload URL and CLI encoding fixes, delete removes local copies. `.env.example` not yet updated.

- 2026-12-20: Strands highlighted in UI, logs, README and writeup; Private mode offered only when Bedrock is in use.

- 2026-12-20: synced view (video beside recipe, word captions, current step); fixed a Windows race that could fail or hang a job while the page polled it.

- 2026-12-20: first real AWS run (CloudFormation stack, S3, DynamoDB) worked end to end; fixed a duplicate CORS origin that blocked the deploy. Writeup and README updated.

- 2026-12-20: slideshow recipe UI on real data (step parts, illustrations, reactions, pause before next step) on `feat/slideshow-ui`; 22 frontend tests pass.

## In progress
Nothing in code. Waiting on the user's machine for real runs.

## Next (user)
AWS account + budget stack, Gemini key, Bedrock Nova access, two consented videos, real run with RECORD_DIR, mini-eval labels, Amplify deploy, demo video, submission form.
