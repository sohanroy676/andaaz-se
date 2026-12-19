# Active Context

<!-- Update at the end of every session. First thing to read when resuming. -->

## Current focus
Repo scaffold (docs, agent config, CI) is done as of 2026-12-19 night. No application code yet. Next is the first ROADMAP milestone, 0.1.0 walking skeleton, due Sun 09:00 IST: upload, ingest, Transcribe, utterance labels, timeline, simple vision, recipe JSON, crude card.

## Decisions
- Final design is `docs/design.md` (rev 3). The user approved the solution; do not reopen it without a reason found in testing.
- Backend runs locally first (FastAPI) and calls AWS services in the cloud; a Lambda deploy is a stretch goal only if all green by Sun 15:00 (ADR 0001).
- Evidence windows depend on cue type, not a fixed window around the word (ADR 0002).
- Gemini Flash free tier is the default vision and reasoning model; Nova 2 Lite via Bedrock is the fallback and the only model in Private mode (ADR 0003). Nova has no audio understanding, so speech always goes through Transcribe.
- Region us-east-1 for everything. Nova 2 Lite needs the cross-region profile ID `us.amazon.nova-2-lite-v1:0`.
- Python package is `backend/andaaz/`, a small change from the sketch in `docs/design.md` section 7.

## Open questions
- Does Transcribe accept `ShowSpeakerLabels` together with multi-language identification (en-IN + hi-IN)? AWS docs do not say. Test first; fallback is the LLM inferring who is speaking.
- Gemini free-tier limits for video input are not published in a form we could read; check in AI Studio before relying on whole-video calls.
- Team size and who owns frontend, backend and demo are not decided.
- Repository licence not chosen. Third-party credits go in `CREDITS.md` once code exists.
- Quality of Nova 2 Lite on Indian cooking video is untested.

## Do tonight
Verify student status on AWS Builder Center; create the AWS account and a $5 budget alert; test one Bedrock Nova call and one Transcribe job; get a Gemini API key; record two consented videos with the phone on a stand and the pan in frame.

## Next step
Create `backend/` (uv project, `andaaz` package, FastAPI skeleton, settings, models layer) and `frontend/` (Vite scaffold, upload page with presigned PUT). See `ROADMAP.md`.
