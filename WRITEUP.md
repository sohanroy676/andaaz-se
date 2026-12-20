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
- **Watch and follow.** The recipe sits beside the video, the spoken words light up as they are said, and the current step follows along.
- Hindi/English toggle, a serving scaler that warns that spices and times do not scale linearly, safety notes (hot ghee, pressure cookers, milk boiling over), a family cookbook, WhatsApp share and a delete button that removes the video and every clip.

## How it works
```
phone video ─▶ ingest (ffmpeg: constant fps, denoised 16 kHz audio, scene cuts, sharpness, motion)
  ─▶ speech to text (Whisper large-v3 on this computer, word timestamps)
  ─▶ utterances ........ [Strands Agents] labels every sentence, cross-checked by a Devanagari/Roman regex
  ─▶ timeline (steps, Meanwhile tracks, open UNTIL conditions, recording cuts)
  ─▶ evidence windows per cue type
  ─▶ vision ............ [Strands Agents] one call per step with that step's frames (≤ 12 per video)
  ─▶ recipe ............ deterministic amounts + [Strands agent with tools] for wording
  ─▶ validator ─▶ clips ─▶ web app
```
The key idea is the **Temporal Cue Resolver**: the frame to look at is not the one at the spoken word. A quantity is checked from 3 s before to 6 s after the words; an "until" cue is checked from the words to the end of the step (until the cook confirms, moves to the next action, or a recording cut), with a frame every 15 s and four dense frames just before the next action. Frames are compared with the step's before-frame, because kitchen lighting and phone auto-exposure change colours.

Amounts follow a fixed precedence: Dadi's answer > clear vision (confidence ≥ 0.7) > a stated amount > the household-measure lexicon > a guess. Sources more than 2× apart become a question. The LLM writes wording only and cannot change an amount (ADR 0004). Anything under 0.6 confidence becomes an Ask Dadi question, never a silent guess.

## Where AWS fits
The reasoning in Andaaz Se runs on **[Strands Agents](https://github.com/strands-agents/sdk-python), the open-source agent framework from AWS**, running on our own computer, and the data lives on **AWS**. Every language and vision call in the pipeline goes through it (`backend/andaaz/models.py`):

| Step | What the Strands agent does |
| --- | --- |
| Sentence labelling | Structured output: cue type, ingredient, amount phrase, target state |
| Watching each step | Images plus structured output: amounts seen, the first frame where "done" holds, look-for cues |
| Writing the recipe | An agent with three tools (`units_lexicon`, `get_transcript`, `get_frames`) writes English and Hindi step text |
| Cook mode help | Answers "how will I know?" from this recipe and transcript only |

Strands let us get validated Pydantic objects back from the model and swap the model provider with one setting. This submission uses Gemini (free tier) as the model behind Strands.

The AWS services we ran (us-east-1):

| Service | What it does here |
| --- | --- |
| Amazon S3 | Private bucket for the uploaded video, stage outputs, frames and clips. The browser uploads and plays media through short-lived presigned URLs; public access is blocked |
| Amazon DynamoDB | On-demand tables for job progress and finished recipes |
| AWS CloudFormation and AWS Budgets | One template (`backend/template.yaml`) creates the bucket, both tables and a $5 budget alert |

Speech to text ran on our own computer (Whisper) and the web app ran locally. The code also has Amazon Bedrock (Nova), Transcribe and Amplify options, which were **not used**: our new account was not authorised to call Bedrock models.

## Results
We ran one home cooking video (200 s) end to end. Whisper produced 268 words in 41 phrases, and the recipe came out with 9 ingredients and 6 steps, each with a clip. The pipeline was unsure about most amounts and asked about them instead of guessing. We have not yet checked the amounts with the cook, so we claim no accuracy figure.

Engineering checks: 100+ backend tests (unit, pipeline on a generated video, API, privacy) and component tests for Ask Dadi and the recipe card run in CI; no test calls a real service.

## Limits and honesty
- No accuracy figure is claimed until the mini-eval in `eval/` has been run with a cook.
- Speech to text on a strong regional accent may be weak, and Whisper does not tell speakers apart.
- The free Gemini tier has a small daily limit and may use what is sent to improve Google products.
- When the pan is out of frame or hidden by steam, the model must answer `visible: false`, and the item becomes a question.
- Processing needs the cook's consent (checkbox at upload). Videos and transcripts of real people are never committed.

## What's next
Tamil and Bengali, a larger evaluation set with more cooks, live capture, and a family cookbook with accounts.

## Team and tools
AI coding tools used are listed in [AI_TOOLS.md](AI_TOOLS.md); third-party projects in [CREDITS.md](CREDITS.md). Licence: MIT.
