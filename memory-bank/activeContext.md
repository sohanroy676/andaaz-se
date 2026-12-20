# Active Context

## Current focus
All code for 0.1.0 to 0.3.0 and the 1.0.0 docs is on `main` (2026-12-19 night). It runs fully offline (synthetic demo video, fixture transcript, no model). What remains needs the user's machine and accounts: real AWS and model runs, mini-eval numbers, Amplify deploy, the demo video and the submission.

## Decisions
- Final design is `docs/design.md` (rev 3). Do not reopen it without a reason found in testing.
- Backend runs locally first (FastAPI); Lambda is a stretch only if all green by Sun 15:00 (ADR 0001).
- Evidence windows by cue type (ADR 0002). Gemini default, Nova fallback and Private mode (ADR 0003).
- Amounts are deterministic; the Strands agent only writes wording and step text with a number+unit is rejected (ADR 0004).
- Every integration has an offline mode switched in `.env`: STORAGE, DB, TRANSCRIBE, MODEL (ADR 0005). RECORD_DIR + MODEL=replay give a safe demo.
- Steps start at a cook's ACTION, or a QUANTITY said with an action verb; actions under 15 s apart share a step unless the step waits on an "until". Only recording cuts (strong scene change + audio jump) split steps, not every scene change (phone video has many).
- An "until" closed by a cut ends 10 s after the cut (the done state shows right after it); the step gets "time unknown, go by look".
- Ask Dadi answers: less = 60-100% of the low end, more = 100-150% of the high end; text answers are parsed with the units lexicon.
- Licence MIT. Python package `backend/andaaz/`. Region us-east-1; Nova profile `us.amazon.nova-2-lite-v1:0`.
- Branches feat/fix/chore/docs merged to main after tests (user said not to wait for review).

- 2026-12-20: build and check the non-AWS app first (Whisper + Gemini free tier), add AWS afterwards. Whisper and Gemini not yet tried on a real cooking video.

- 2026-12-20: the submission is the local build. AWS part is Strands Agents (event page allows open source without an account); no AWS cloud services. Student verification done. Next: UI polish, demo video, submit before midnight IST.

## Open questions
- Speaker labels with multi-language ID: code retries without them if rejected; confirm on the first real run.
- Gemini free-tier video limits; Nova 2 Lite quality on Indian cooking video: untested.
- Team size and roles not decided.
- Real mini-eval numbers for WRITEUP.md.

## Next step
User: follow `docs/SETUP_GUIDE.md` and `docs/DEMO_RUN_GUIDE.md`, run two consented videos with `RECORD_DIR`, fill `eval/labels/`, run `cli baseline` and `cli score`, put numbers in WRITEUP.md, deploy Amplify, record the demo (show S3, Transcribe, DynamoDB, Bedrock Private mode).
