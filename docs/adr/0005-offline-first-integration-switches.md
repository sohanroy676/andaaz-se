# ADR-0005: Every integration has an offline mode, switched in .env

## Status
Accepted

## Date
2026-12-19

## Context
We build in a sandbox without AWS keys, a Gemini key or consented test videos, and the demo must not depend on a free tier being up.

## Decision
Settings switch each integration: `STORAGE=local|s3`, `DB=local|dynamodb`, `TRANSCRIBE=fixture|aws`, `MODEL=offline|replay|gemini|nova`. Defaults are all offline. `MODEL=offline` means every model stage uses its deterministic fallback (regex labels, template wording, no vision). `RECORD_DIR` saves every model reply of a real run; `MODEL=replay` with `REPLAY_DIR` plays them back for a safe demo. A synthetic demo video (ffmpeg test pattern, scripted transcript, no real person) runs the whole chain in tests and in the web app (`POST /api/demo`).

## Alternatives considered
- LocalStack for S3 and DynamoDB: heavier, and Transcribe and Bedrock still need real AWS.
- Mocks only in tests: the app would not run on a fresh clone.

## Consequences
CI and a fresh clone run end to end. Real runs need `.env` filled in (see README). Local storage signs its upload and media URLs with an HMAC; S3 uses presigned URLs. The demo video shows the pipeline mechanics, not recognition quality.
