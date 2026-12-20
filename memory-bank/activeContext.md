# Active Context

## Current focus
2026-12-20 evening: the local build works end to end on a real video and is on `main` (CI green). Remaining: UI polish (teammate), demo video, submission before midnight IST (target 21:30).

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

- 2026-12-20 19:22: real AWS run succeeded: S3 + DynamoDB (stack `andaaz`, us-east-1), Gemini + Whisper. Bedrock refused every call (`Operation not allowed`, account not authorised); not used. Settings are at the end of `.env` under `# aws-run-start`. Captions and steps matched the video on recipe1.

- 2026-12-20 evening: recipe page is video + slideshow (`components/SlideshowRecipe.tsx`, `slides.ts`, `reactions.ts`), replacing `SyncedVideo.tsx` and the card list. On branch `feat/slideshow-ui` (includes PR #2); not yet checked in a browser or merged. If it is not right, demo from `main`.

## Open questions
- Speaker labels with multi-language ID: code retries without them if rejected; confirm on the first real run.
- Gemini free-tier video limits; Nova 2 Lite quality on Indian cooking video: untested.
- Team size and roles not decided.
- Real mini-eval numbers for WRITEUP.md.

## Next step
1. UI polish in `frontend/src/` (home page, styling, phone layout). Keep the synced view (`components/SyncedVideo.tsx`, `sync.ts`), the Strands lines in the footer and recipe header, and the hidden Private mode. Run `npm run lint`, `npm test`, `npm run build`.
2. Check on a real recipe that captions and steps match the video.
3. Record the demo with `docs/DEMO_RUN_GUIDE.md` Run 3, add the link to `WRITEUP.md`, submit.

Run it: `docs/NO_AWS_DEMO_GUIDE.md` (Whisper + Gemini free tier, no AWS account). Ignore the AWS setup steps unless adding cloud services. `.env.example` does not list the new settings (`TRANSCRIBE=whisper`, `NOVA_FALLBACK`, `GEMINI_MODEL=gemini-3.5-flash-lite`); the guide does. `uv sync` downloads about 1 GB of NVIDIA libraries on Windows, and the first transcription downloads a 3 GB model.
