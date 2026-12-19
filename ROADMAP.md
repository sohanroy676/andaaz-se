# Roadmap

Goal: a working Andaaz Se demo submitted to the WeMakeDevs AWS Winter hackathon. **Hard deadline Sun 20 Dec 2026, 23:59 IST; we submit by 21:30 IST.** Plan details and rationale: `docs/design.md`.

Versioning is MAJOR.MINOR.PATCH. `0.x` milestones are build gates: each one leaves `main` runnable and demoable at that level. `1.0.0` is the submitted build. Patch versions are fixes only. Times are IST.

## 0.0.1 Scaffold (DONE 2026-12-19)
- Docs, agent rules, CI, memory bank, design and research.

## 0.1.0 Walking skeleton (by Sun 09:00) — CODE DONE 2026-12-19 (offline; real AWS runs pending keys)
- AWS account, $5 budget alert, student verification, Gemini key, Nova and Transcribe test calls.
- `backend/` and `frontend/` scaffolds; upload with presigned PUT to S3.
- ingest, Transcribe (test speaker labels with multi-language ID), utterance labels, simple timeline, simple vision, recipe agent with structured output, crude recipe card from real JSON.
- Gate: a sample video produces a recipe card end to end, even if rough.

## 0.2.0 Reliable core (by Sun 13:00) — CODE DONE 2026-12-19 (verified on the synthetic demo video)
- Cue-type evidence windows and open "until" conditions (ADR 0002), recording-cut detection, motion and sharpness scoring.
- Validator, clips and thumbnails, DynamoDB job and recipe storage, Ask Dadi loop, Private mode with its test.
- Gate: the delayed "jab tak ... golden brown" case works on a real video; one question answered updates the recipe.

## 0.3.0 Product polish (by Sun 16:00) — CODE DONE 2026-12-19 except the Amplify deploy and real mini-eval numbers
- Cook mode (timers, read-aloud), Hindi/English toggle, serving scaler, mobile layout, error states.
- Baseline vs. Andaaz Se comparison and mini-eval numbers.
- Amplify deploy. Lambda deploy only if everything is green by Sun 15:00.
- Code freeze at 17:00; only 0.3.x fixes after that.

## 1.0.0 Submission (by Sun 21:30) — README, WRITEUP, AI_TOOLS, CREDITS, LICENSE written; results table, demo video and form are the user's
- Public repo with README, WRITEUP.md, AI_TOOLS.md, CREDITS.md; no secrets in history.
- Demo video of at most 3 minutes on YouTube (unlisted), checked while logged out. It must show the AWS console (S3, Transcribe, DynamoDB), the recipe card with a Start to Done pair, Ask Dadi and Private mode.
- Submission form filed with the repo, writeup and video.

## Cut order if behind
Drop from the top first: WhatsApp share, family cookbook, cook-mode chat, voice answers, Meanwhile tracks, Lambda deploy, Hindi toggle.
Never cut: Transcribe, utterance labels, until-cue windows, vision, ranges with provenance, cue clips, Ask Dadi.

## After the hackathon (not committed)
More dishes and languages (Tamil, Bengali), a proper evaluation set with more cooks, a family cookbook with accounts, live capture, nutrition estimates.
