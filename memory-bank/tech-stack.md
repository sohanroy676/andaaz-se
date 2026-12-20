# Tech stack

## Choices
| Area | Choice | Notes |
| --- | --- | --- |
| Backend | Python 3.12, uv, FastAPI, Pydantic 2, boto3 | Runs locally first; Lambda is a stretch |
| Agents | Strands Agents (`strands-agents[gemini]`) | Apache 2.0; Gemini and Bedrock providers; structured output |
| Speech | Amazon Transcribe batch | Multi-language ID en-IN + hi-IN, custom vocabulary, word timestamps; backup Groq whisper-large-v3 (25 MB free tier) |
| Vision and reasoning | Gemini Flash (free tier); Bedrock Nova 2 Lite fallback | Nova ignores audio. Gemini free tier data may be used by Google |
| Media | ffmpeg, OpenCV | Open source |
| Storage and data | S3 (private), DynamoDB | Presigned URLs only |
| Frontend | React, Vite, TypeScript, Tailwind | Hosted on Amplify; Web Speech API for read-aloud |
| Tests and checks | pytest, ruff, mypy, gitleaks | CI in `.github/workflows/ci.yml` |

## Commands
- Backend: `cd backend && uv sync` · `uv run pytest` · `uv run ruff check . && uv run ruff format .` · `uv run mypy andaaz` · `uv run uvicorn andaaz.api:app --reload`
- Frontend: `cd frontend && npm ci` · `npm run dev` · `npm run lint` · `npm run build`
- CLI: `uv run python -m andaaz.cli demo` · `run <video> [--transcript f] [--private]` · `answer <id> <qid> <choice>` · `baseline <id>` · `score <id> --labels f`
- Frontend tests: `npm test` (Vitest)

## Environment
Names are in `.env.example`. Switches: `STORAGE=local|s3`, `DB=local|dynamodb`, `TRANSCRIBE=fixture|aws|gemini|whisper`, `NOVA_FALLBACK=false|true`, `WHISPER_MODEL|DEVICE|LANGUAGE`, `MODEL=offline|replay|gemini|nova` (defaults offline). Others: `AWS_REGION`, `S3_BUCKET`, `DDB_*_TABLE`, `MODEL`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `BEDROCK_MODEL_ID`, `GROQ_API_KEY`, `MAX_VISION_CALLS`, `MAX_VIDEO_MINUTES`. AWS credentials come from the default boto3 chain, never from the repo.

## Cost and limits (checked 2026-12-19)
- AWS Free plan: up to $200 credits, 6 months. Transcribe about $0.024/min. Set a $5 AWS Budgets alert on day one.
- Transcribe multi-language ID wants at least 30 s of speech and 2 or more language options; custom language models and redaction are not supported with it.
- Nova video: one video per request, 25 MB as base64 or up to 1 GB from S3, 1 fps sampling up to 16 min, no audio.
- Budget at most 12 vision calls per video; retry with backoff, then fall back to Nova.
