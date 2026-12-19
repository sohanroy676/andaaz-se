# Andaaz Se: FINAL design (rev 3)
Date: 19 Dec 2026, 23:45 IST · Deadline: **Sun 20 Dec, 23:59 IST** · Research: [research.md](research.md)
This doc replaces all earlier revisions. The critique history is in Appendix A.

---
## 1. Pitch
**"Dadi ka andaaz, ab har kisi ke liye."** Upload a phone video of someone cooking and talking. Andaaz Se turns it into a recipe a first-timer can follow.
- Every "thoda sa", "itna" and "jab tak" is resolved against **the right moment of the video**.
- Amounts are shown as **honest ranges** with their source (said, seen, or inferred).
- Every step comes with a looping **"it should look like this"** clip.
- Anything uncertain becomes a short **Ask Dadi** question instead of a guess.

**Why it beats existing tools:** current video-to-recipe apps take creator videos via a URL. They don't support Hindi or Hinglish, keep vague amounts as text, and never show the visual cue. The demo shows a side-by-side against a one-shot LLM baseline (section 9).

## 2. Free stack (verified 19 Dec)
| Role | Choice | Free how | Notes |
|---|---|---|---|
| Frontend hosting | **AWS Amplify Hosting** | Free plan or credits | React + Vite + Tailwind, mobile-first |
| Storage | **Amazon S3** (private bucket) | Credits | Presigned PUT and GET only, **no public bucket** |
| Database | **Amazon DynamoDB** | Always-free 25 GB | 2 tables: Jobs, Recipes |
| Speech-to-text | **Amazon Transcribe** batch | Credits (~$0.024/min) | Multi-language ID en-IN + hi-IN. Word timestamps. Custom vocabulary. |
| Agent framework | **Strands Agents** (AWS OSS) | Free | Gemini and Bedrock providers. Image and video content blocks verified. |
| Main model | **Gemini Flash** (AI Studio free tier) | Free | ⚠ Free-tier data is used by Google to improve products |
| AWS model / private mode | **Bedrock Nova 2 Lite** (`us.amazon.nova-2-lite-v1:0`, us-east-1) | Credits | Text, image and video. **No audio.** Needs a cross-region profile ID. |
| Backup speech-to-text | Groq whisper-large-v3 | Free tier (25 MB) | Only if Transcribe fails on a sample |
| Media processing | ffmpeg + OpenCV | OSS | |
| Read-aloud | Browser Web Speech API (hi-IN / en-IN) | Free | Polly not needed |
| Guardrail | AWS Budgets alert at $5 | Free | Set up on day one |

**Region:** use **us-east-1** for everything. Transcribe, Bedrock and Amplify are all available there, and the Nova US profile works from it.

## 3. User flow (screens)
1. **Home**: "Save a family recipe". Shows 3 recording tips (phone on a stand, pan in frame, landscape) and a consent checkbox for the person filmed.
2. **Upload**:
   - The video (≤ 15 min, ≤ 1 GB) goes straight to S3 by presigned PUT.
   - Optional fields: cook's name, dish, servings, "your katori ≈ __ ml", and a **Private mode** toggle (Nova only, no Gemini).
3. **Processing**: live stages (Listening → Understanding → Finding andaaz moments → Watching → Writing). If a stage fails, the user sees a clear error and a Retry button.
4. **Ask Dadi** (3-6 questions max). Each question shows a frame or clip:
   - "At 04:12 she said *itna ghee*. Looks like 2-3 tbsp. Right?" → Less / About right / More / Don't know
   - The user can type or record a voice answer. Voice answers go through Transcribe.
   - "Don't know" keeps the range and adds a note.
5. **Recipe card**:
   - **Ingredients:** each shows a range, Dadi's own words, a badge (🗣 said / 👁 seen / 🧠 inferred), and a tap-to-jump timestamp.
   - **Before you start:** prerequisites that happened off camera, such as "carrots grated" or "khoya ready".
   - **Steps:**
     - Each step has a **Start → Done** thumbnail pair and a looping done-clip.
     - "Look for" cues (colour, texture, 👃 smell, 👂 sound), heat, and time range.
     - Concurrent work is labelled "**Meanwhile**".
   - Hindi/English toggle.
   - Serving scaler: scales amounts, but warns that **times and spices don't scale linearly**.
   - Share to WhatsApp as a link.
6. **Cook mode**:
   - One step at a time, in large text, with the clip looping.
   - Timers, read-aloud, and a "kaise pata chalega?" (how will I know?) chat grounded only in this recipe and transcript.
7. **Family cookbook**: saved recipes, credited to the cook.

## 4. Architecture
```
Phone / browser (React on Amplify)
  │ presigned PUT                           ▲ GET job status / recipe, POST answers, POST chat
  ▼                                         │
S3 raw/{job}.mp4 ─────────────▶  Backend API + pipeline (Python, FastAPI)
                                   PRIMARY: runs locally (laptop)  ·  STRETCH: Lambda container + Function URL
                                   │
   1 ingest      ffmpeg: CFR 720p, loudnorm+denoise 16k wav, scene cuts, blur scores → S3 work/
   2 transcribe  Amazon Transcribe (multi-lang ID en-IN/hi-IN, custom vocab, speaker labels*) → words+times
   3 utterances  split + merge unfinished clauses; LLM labels (cue_type, target_state, speaker_role, links_to)
   4 timeline    steps, Meanwhile tracks, open UNTIL conditions, recording cuts
   5 windows     evidence window per cue type; sharpest+most-motion frames
   6 vision      per-step batched call (Gemini Flash ▸ Nova 2 Lite), before/after comparisons
   7 agent       Strands recipe agent (structured output, Pydantic) + tools: units_lexicon, get_transcript, get_frames
   8 validate    schema + rules (+1 self-repair) → questions, warnings
   9 clips       4 s muted done-clips + thumbnails → S3 clips/ (presigned GET)
                                   │
                                   ▼
                       DynamoDB Jobs (stage, error) · Recipes (JSON)  ── Ask Dadi answers → agent "revise"
```
`*` Speaker labels combined with multi-language ID is **not confirmed by AWS docs**. Test it on day one. If the API rejects it, the LLM infers speaker roles from the text (questions vs. instructions).

**Model routing:** one env flag `MODEL=gemini|nova`. Private mode forces Nova. Every model call goes through Strands, so swapping models needs no code change.

## 5. Pipeline in detail
**1. Ingest (ffmpeg)**
- `-vf scale=-2:720 -fps_mode cfr -r 24`. Phone videos often have a **variable frame rate**, which makes frame timestamps drift from audio. Forcing a constant rate prevents this.
- Audio: `-af highpass=80,afftdn,loudnorm -ac 1 -ar 16000`. This handles sizzle, cooker whistles, and a cook far from the mic.
- Scene changes: `select='gt(scene,0.3)'`.
- Blur score per sampled frame (Laplacian variance), used to skip frames where steam or motion blurs the picture.
- Reject videos over 15 min (cost and latency guard).

**2. Transcribe**
- Settings: `IdentifyMultipleLanguages`, `LanguageOptions=[en-IN,hi-IN]`, custom vocabulary (ghee, elaichi, khoya, kadhai, chashni, tadka…) via `LanguageIdSettings`, `ShowSpeakerLabels` with `MaxSpeakerLabels=3`.
- Hindi comes back in **Devanagari** and English in Roman script. Everything downstream must handle both.
- If the transcript is unusable on the test video: switch to Groq Whisper, and keep Transcribe for voice answers.

**3. Utterances**
- Split at pauses longer than 0.7 s. Merge clauses that end unfinished ("jab tak", "tab tak", "jaise hi", trailing "na").
- One batched text-only LLM call returns, for each utterance:
  - `cue_type`: QUANTITY · ACTION · UNTIL_STATE · DURATION · SENSORY · TIP · CONFIRM · QUESTION · CHATTER
  - `target_state`, `ingredient`, `phrase`
  - `speaker_role` (cook or filmer)
  - `links_to` (a CONFIRM points to its UNTIL; an answer points to the filmer's QUESTION)
- **The filmer's questions are gold.** "Kitna daalu?" → "Bas itna" pairs are linked and grounded together.
- A regex over Devanagari plus Roman variants catches anything the LLM misses.

**4. Timeline**
- A step starts at an ACTION or a scene change, and ends when the next step's first action begins.
- **Meanwhile:** if an action happens on a different vessel while a step is open (e.g. milk boiling while carrots cook), it goes on a parallel track.
- **Open conditions:** an UNTIL stays open until a linked CONFIRM, the next action on the same vessel, or a cut closes it.
- **Cuts:** a scene change plus an audio discontinuity. A step spanning a cut gets "time unknown, go by look".
- **Repeated additions** (e.g. sugar added twice) are summed into one ingredient line, and each step keeps its own amount.
- **Off-camera prerequisites** (the video starts with carrots already grated) are inferred and marked 🧠.

**5. Evidence windows**
| Cue | Window | Frames kept |
|---|---|---|
| QUANTITY / ACTION / gesture | utterance start −3 s to end +6 s | Top 3 by motion near the vessel × sharpness |
| UNTIL_STATE | utterance → step end | One every 15-20 s, plus 4 dense frames in the last 15 s before the next action |
| CONFIRM | ±3 s around the confirm | Added to the linked UNTIL |
| DURATION | none | Compare the stated duration with real elapsed time. A mismatch of more than 1.5× becomes a question. |
| SENSORY | none | Text-only cue |

**6. Vision**
- **One call per step** with all of that step's frames, labelled with timestamps. Budget: **12 calls or fewer per video**, retried with backoff, falling back to Nova.
- The model is asked: did it happen, how much (relative to ladle, katori or hand), and the state at each frame. For UNTIL cues: the **first frame where `target_state` holds** and the final state.
- It must answer **relative to the before-frame**, because auto-exposure and kitchen lighting change colours.
- It returns `visible:false` when the pan is out of frame or steam hides it. That item becomes a question, not a guess.
- An "aise" gesture showing **method** (how to stir or fold) is tagged as a technique and gets a clip, not a quantity.

**7. Recipe agent (Strands)**
- Input: utterances, timeline, vision notes, user metadata.
- Tools:
  - `units_lexicon(phrase, katori_ml?)` → range. Includes chutki, mutthi, chammach, bada chammach, katori, glass, "ek ubaal".
  - `get_transcript(t0,t1)`
  - `get_frames(step)`
- Output: Pydantic `Recipe`, using Strands structured output so the JSON is always valid.
- **Which source wins when amounts disagree:** Dadi's answer > clear vision (≥ 0.7 confidence) > a stated amount > the lexicon range > the LLM's guess. A disagreement of more than 2× becomes a question.
- Fields with confidence below 0.6 become questions. At most 6 questions, ranked by impact (sugar and ghee before garnish).

**8. Validator** (deterministic, with one self-repair retry). It checks that:
- every ingredient is used in a step;
- every step has evidence or is marked 🧠;
- every quantity has a range;
- times are within the video length.
Safety notes are added for hot ghee, pressure cookers, milk boiling over, and raw eggs or meat.

**9. Clips**
- A 4 s muted H.264 clip of the **done** frame (UNTIL cues) or the action (QUANTITY cues), plus Start and Done thumbnails.
- Served through presigned GET URLs.

## 6. Data model (DynamoDB)
- **Jobs:** `{job_id, stage, error, created, video_key, private_mode, recipe_id}`.
- **Recipes:** `{id, title, cook, servings, utensil, prerequisites[], ingredients[{name,name_hi,qty:{min,max,unit},said,provenance,evidence_ts[],confidence,user_confirmed}], steps[{n,text,quote,start,end,track,look_for[],sensory[],heat,minutes:{min,max}|"unknown",before_thumb,done_thumb,clip}], questions[], warnings[], eval:{confirmed,total}}`.

## 7. Repo
See `memory-bank/architecture.md` for the current folder tree. Backend is `backend/andaaz/` (package), frontend is `frontend/`, evaluation scripts are `eval/`.
Never commit API keys: `.env` is gitignored, `.env.example` lists names only.

## 8. Build plan: walking skeleton first
**Rule:** have a crude end-to-end result by **Sun 09:00**, then make each stage smarter. Every later stage depends on the timeline, so don't polish any one stage before the whole chain works.
| Time (IST) | Backend | Frontend | Content and ops |
|---|---|---|---|
| **Now-01:00** | AWS account, budget alert, Bedrock Nova test call, Gemini key, **student verification on Builder Center** | Vite scaffold, upload with presigned URL | Record 2 consented videos (gajar halwa + one more winter dish). Phone on a stand. |
| 01:00-04:00 | ingest + Transcribe (test speaker labels) + utterances (LLM labels) | Recipe card from mock JSON | Lexicon YAMLs, custom vocab |
| 04:00-09:00 | timeline, windows, vision (simple), agent (structured), **skeleton end-to-end ✅** | Processing view, clip player | Sleep in shifts |
| 09:00-13:00 | Validator, clips, Ask Dadi loop, DynamoDB, Private mode | Ask Dadi screen, cook mode, Hindi toggle | Run eval on video 2, tune prompts |
| 13:00-16:00 | Baseline vs. ours eval numbers; **Lambda deploy only if all green by 15:00** | Amplify deploy, mobile polish | Architecture diagram, README, WRITEUP, AI_TOOLS, CREDITS |
| 16:00-20:00 | **Code freeze 17:00**, bug fixes only | | Record and edit the 3-min demo, upload to YouTube (unlisted) |
| **20:00-21:30** | **Submit** (2.5 h buffer) | | Check that the YouTube link plays when logged out |

**Cut order if behind** (drop from the bottom first): WhatsApp share → family cookbook → cook-mode chat → voice answers → Meanwhile tracks → Lambda deploy → Hindi toggle. **Never cut:** Transcribe, utterance labels, UNTIL windows, vision, provenance ranges, cue clips, Ask Dadi.
**Team size:** with fewer than 3 people, merge the Frontend and Content columns and cut from the list earlier.

## 9. Proof for judges
- **Baseline comparison:** the same video goes through one Gemini prompt ("write the recipe"). Show it on screen next to Andaaz Se for the same 3 items (e.g. "2 tbsp ghee" with no evidence vs. "30-45 ml 👁 04:12" with a frame).
- **Mini-eval in the writeup:** on 2 videos, report the % of quantities Dadi confirmed, the % of UNTIL done-frames judged correct, and the number of questions asked. Report the real numbers, even if they're modest.
- **AWS visible:** the demo shows the S3 object, the Transcribe job (with hi-IN detected), the DynamoDB item, the Bedrock Private-mode run, the Amplify URL, and the Strands code.

## 10. Demo script (≤ 3:00)
- **0:00-0:20** Dadi: "thoda sa ghee… jab tak rang na badal jaaye." A first-timer: "Kitna? Kab tak?"
- **0:20-0:45** Upload on a phone, then stage progress. Cut to the AWS console: S3, Transcribe (hi-IN + en-IN), DynamoDB.
- **0:45-1:30** Recipe card: "thoda sa" → 30-45 ml 👁 with a frame. "Jab tak" → Start → Done pair (~8 min) with a looping clip.
- **1:30-1:55** Baseline vs. Andaaz Se, side by side.
- **1:55-2:15** Ask Dadi: answer one question and the recipe updates. Private mode switches to Nova.
- **2:15-2:45** Architecture: S3, Transcribe, Strands, Gemini/Nova, DynamoDB, Amplify.
- **2:45-3:00** Impact: family recipes saved before they're lost. Next: more languages.

## 11. Risks
| Risk | Mitigation |
|---|---|
| Gemini free-tier limit or outage during the demo | Pre-processed cached recipe; `MODEL=nova` |
| Transcribe weak on the dialect | Custom vocab, vision cross-check, Groq Whisper backup |
| Speaker labels rejected with multi-language ID | The LLM infers speaker roles |
| Pan not visible or steam | `visible:false` → Ask Dadi |
| Wrong step boundaries cascade into everything | Gemini's step proposal is cross-checked against Transcribe times; the user can tap "this is wrong" on a step |
| VFR or rotation timestamp drift | CFR re-encode with autorotate |
| Public repo leaks keys | `.gitignore`, `.env.example`, scan before push |
| Privacy of the family member | Consent checkbox, Private mode, delete button, no public bucket |
| Unverified student status | Verify on Builder Center tonight |
| Late submission | Freeze at 17:00, submit by 21:30 |

## Appendix A: critique log
- **Rev 1** fixed v1 (a single black-box call): split into evidence stages, ranges with provenance, Ask Dadi, cue clips, and real AWS usage.
- **Rev 2** fixed fixed-time frame grabs: the Temporal Cue Resolver (utterances, step timeline, per-cue windows, open conditions, cuts). Also: script-aware triggers, local-first backend, rate-limit budget, a no-guess rule when the pan isn't visible.
- **Rev 3** (this doc) found and fixed:
  1. The **filmer's questions** were ignored. They are now linked Q&A cues.
  2. **Speaker labels** were missing (verification noted).
  3. **Variable-frame-rate drift** between audio and frames.
  4. **Kitchen noise** in the audio (denoise + loudnorm).
  5. **Blurry or steamy frames** (sharpness filter).
  6. **Lighting and auto-exposure** changing colour (compare against the before-frame).
  7. **Parallel actions** (Meanwhile tracks).
  8. **Off-camera prerequisites**.
  9. **Repeated additions** of one ingredient.
  10. **Method gestures** vs. quantity gestures.
  11. **Serving-scaler non-linearity**.
  12. **Public S3 bucket**, now presigned only.
  13. **API keys in a public repo**.
  14. The **Nova cross-region profile ID**.
  15. **Region choice**.
  16. **Strands structured output** so the JSON is always valid.
  17. **Ranking the questions** (max 6, by impact).
  18. **"Don't know" answers**.
  19. **Recording tips** for better input.
  20. A **baseline comparison** for judges.
  21. A **walking-skeleton build order** and cut list.
  22. **Student verification** as a task for tonight.
  23. **Earlier submission** (21:30).
  24. **Read-aloud** via the free Web Speech API instead of Polly.

## Sources
- AWS Free plan: https://aws.amazon.com/about-aws/whats-new/2025/07/aws-free-tier-credits-month-free-plan
- Transcribe multi-language ID: https://docs.aws.amazon.com/transcribe/latest/dg/lang-id-batch.html · Diarization: https://docs.aws.amazon.com/transcribe/latest/dg/diarization.html
- Nova 2 Lite model card: https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-nova-2-lite.html · Nova limits: https://docs.aws.amazon.com/nova/latest/userguide/prompting-vision-limitations.html
- Gemini pricing: https://aistudio.google.com/docs/pricing · Strands Gemini provider: https://strandsagents.com/docs/user-guide/concepts/model-providers/google/
- Groq speech-to-text: https://console.groq.com/docs/speech-to-text
- Hackathon rules: https://www.wemakedevs.org/aws/rules
