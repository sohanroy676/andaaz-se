# Andaaz Se: Dadi ka andaaz, ab har kisi ke liye

**WeMakeDevs AWS Winter hackathon · idea: Andaaz Se · theme: winter and festive cooking**

Repo: https://github.com/sohanroy676/andaaz-se · Demo video: _(YouTube link, added at submission)_

## The problem
Winter in India means gajar ka halwa, til ke laddoo and sarson ka saag, mostly cooked by grandparents who never wrote anything down. They measure by feel: "thoda sa ghee", "itna cheeni", "jab tak rang badal na jaaye". A phone video keeps the moment, but a first-timer watching it still asks: how much is "itna"? Until what, exactly?

Existing video-to-recipe apps take creator videos from a URL, do not handle Hindi or Hinglish, keep the vague words as text and never show what "done" looks like.

## What we built
Upload a phone video of someone cooking and talking. Andaaz Se returns a recipe a first-timer can follow:
- **Honest ranges with proof.** "Thoda sa ghee" becomes "30-45 ml", with the cook's own words, a badge (🗣 said, 👁 seen, 🧠 inferred, ✅ Dadi's answer) and a tap-to-jump timestamp in the video.
- **"It should look like this."** Every step has a Start and Done picture pair and a 4-second looping clip of the done state, even when "jab tak golden brown" was said minutes before it happened.
- **Ask Dadi.** Anything uncertain becomes one of at most six questions, each with the frame from the video. One tap ("less", "about right", "more") or a typed answer ("do chammach") updates the recipe at once.
- **Cook mode.** One step at a time, timers from the real elapsed time, read-aloud in Hindi or English, and a "kaise pata chalega?" helper grounded only in this recipe and transcript.
- **Private mode.** Uses only Amazon Bedrock (Nova 2 Lite); nothing goes to Gemini. A test enforces this.
- Hindi/English toggle, a serving scaler that warns that spices and times do not scale linearly, safety notes (hot ghee, pressure cookers, milk boiling over), a family cookbook, WhatsApp share and a delete button that removes the video and every clip.

## How it works
```
phone ─presigned PUT─▶ S3 raw/ ─▶ ingest (ffmpeg: constant fps, denoised 16 kHz audio, scene cuts, sharpness, motion)
  ─▶ Amazon Transcribe (multi-language ID en-IN + hi-IN, word timestamps, speaker labels, custom vocabulary)
  ─▶ utterances (split at pauses, merge "jab tak ..." clauses, one batched LLM labelling call + Devanagari/Roman regex cross-check)
  ─▶ timeline (steps, Meanwhile tracks, open UNTIL conditions, recording cuts)
  ─▶ evidence windows per cue type ─▶ vision: one batched call per step (≤ 12 per video)
  ─▶ recipe: deterministic amounts + Strands agent for wording ─▶ validator ─▶ clips ─▶ DynamoDB ─▶ web app
```
The key idea is the **Temporal Cue Resolver**: the frame to look at is not the one at the spoken word. A quantity is checked from 3 s before to 6 s after the words; an "until" cue is checked from the words to the end of the step (until the cook confirms, moves to the next action, or a recording cut), with a frame every 15 s and four dense frames just before the next action. Frames are compared with the step's before-frame, because kitchen lighting and phone auto-exposure change colours.

Amounts follow a fixed precedence: Dadi's answer > clear vision (confidence ≥ 0.7) > a stated amount > the household-measure lexicon > a guess. Sources more than 2× apart become a question. The LLM writes wording only and cannot change an amount (ADR 0004). Anything under 0.6 confidence becomes an Ask Dadi question, never a silent guess.

## Built on AWS
- **Amazon S3**: private bucket, presigned PUT and GET only, lifecycle on raw uploads.
- **Amazon Transcribe**: batch jobs with multi-language identification (hi-IN + en-IN), word timestamps, speaker labels and a custom vocabulary of kitchen words.
- **Strands Agents** (AWS open source): every model call, structured output, and the recipe agent's tools (`units_lexicon`, `get_transcript`, `get_frames`).
- **Amazon Bedrock, Nova 2 Lite** (`us.amazon.nova-2-lite-v1:0`): fallback model and the only model in Private mode.
- **Amazon DynamoDB**: Jobs and Recipes tables.
- **AWS Amplify Hosting**: the web app (`amplify.yml`).
- **AWS CloudFormation and Budgets**: `backend/template.yaml` creates the bucket, tables and a $5 alert.

Gemini Flash (free tier) is the default vision model to keep the project free.

## Results
_Measured on consented videos with the mini-eval in `eval/` (fill in after the runs; report the real numbers even if modest):_

| Video | Quantities confirmed by the cook | "Until" done-frames judged correct | Questions asked |
| --- | --- | --- | --- |
| Gajar ka halwa | _tbd_ | _tbd_ | _tbd_ |
| Second winter dish | _tbd_ | _tbd_ | _tbd_ |

Baseline comparison (`uv run python -m andaaz.cli baseline <id>`): the same transcript through one "write the recipe" prompt gives single numbers with no timestamp or provenance; the table in `eval/results/` shows both side by side.

Engineering checks: 100+ backend tests (unit, pipeline on a generated video, API, privacy) and component tests for Ask Dadi and the recipe card run in CI; no test calls a real service.

## Limits and honesty
- Accuracy is only claimed for what the mini-eval measures.
- Transcribe on a strong regional accent may be weak; the custom vocabulary and the vision cross-check help, and a wrong amount ends up as a question rather than a confident number.
- When the pan is out of frame or hidden by steam, the model must answer `visible: false`, and the item becomes a question.
- Processing needs the cook's consent (checkbox at upload). Videos and transcripts of real people are never committed.

## What's next
Tamil and Bengali, a larger evaluation set with more cooks, live capture, and a family cookbook with accounts.

## Team and tools
AI coding tools used are listed in [AI_TOOLS.md](AI_TOOLS.md); third-party projects in [CREDITS.md](CREDITS.md). Licence: MIT.
