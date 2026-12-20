# Andaaz Se: demo run guide

Three runs, each with exact steps. Do them in this order:

1. **Smoke run (5 min, no keys):** proves the install works.
2. **Real run (30–45 min):** a real consented video through AWS and the models, plus the mini-eval numbers.
3. **Demo recording (≤ 3 min video):** the script, what to show, and the fallbacks.

Prerequisite for run 2 and 3: everything in [SETUP_GUIDE.md](SETUP_GUIDE.md). Run all backend commands **from the `backend/` folder** (paths like `var/` are relative to it). Change settings only in the `.env` file at the repo root, then **restart the backend**.

---

## Run 1: smoke run, offline (no keys, no AWS)
Uses a generated test video (coloured frames, a tone, one recording cut) and a scripted Hinglish transcript. No real person. It shows the mechanics, not recognition quality.

1. Make sure `.env` has the offline defaults: `STORAGE=local`, `DB=local`, `TRANSCRIBE=fixture`, `MODEL=offline` (that is what `.env.example` ships).
2. Command line:
   ```bash
   cd backend
   uv run python -m andaaz.cli demo
   ```
   **Expect:** a recipe printed: ingredients (ghee 15–45 ml inferred, carrot 1 kg said, milk 500 ml, sugar 150–200 ml, cardamom 4 pieces, khoya), a "Before you start: carrot, grated" line, 5 steps (step 2 marked "time unknown, go by look" because of the recording cut), up to 6 Ask Dadi questions, safety notes. It ends with `Recipe id: <id>`.
3. Answer a question from the command line:
   ```bash
   uv run python -m andaaz.cli answer <id> qty-ghee right
   ```
   **Expect:** ghee now shows `[user, conf 1.00]` and the question disappears.
4. Web app:
   ```bash
   cd ../frontend && npm run build && cd ../backend
   uv run uvicorn andaaz.api:app --port 8000
   ```
   Open http://127.0.0.1:8000 > **Try the demo video**.
   **Expect:** five progress steps (Listening, Understanding, Finding andaaz moments, Watching, Writing), then the **Ask Dadi** tab with question cards (a frame, a timestamp, buttons). Tap **About right** on one; it shows ✓. Tap **See the recipe**: ingredient ranges with badges, "▶ 00:12" jump links, Start/Done picture pairs, tapping Done plays a 4 s clip, Hindi toggle (हिंदी), servings +/− (spices say "not scaled, add to taste"), **Cook mode**.
5. For live frontend editing use `cd frontend && npm run dev` and open http://localhost:5173 (it proxies `/api` to port 8000).

If step 2 fails: `ffmpeg -version` must work; if the error mentions a module, re-run `cd backend && uv sync`.

---

## Run 2: real run on a real video

### 2a. Prepare the video
- Phone on a stand, **landscape**, pan in frame, cook speaking Hindi/English (Hinglish), someone asking "kitna daalna hai?" is a bonus. 2–8 minutes. Include at least one vague amount ("thoda sa ghee") and one "jab tak ... " cue.
- Get the cook's **consent** (you will tick the box in the app). Do not commit the video: put it in `samples/` (gitignored) or anywhere outside the repo.
- Transcribe multi-language ID needs at least 30 seconds of speech.

### 2b. Switch to real services
In `.env` set (see SETUP_GUIDE Part 7): `STORAGE=s3`, `DB=dynamodb`, `TRANSCRIBE=aws`, `MODEL=gemini`, `S3_BUCKET`, `GEMINI_API_KEY`, the two `TRANSCRIBE_VOCAB_*`.
Also add a recording folder so the model replies are saved for a safe replay later:
```
RECORD_DIR=var/replay/halwa
```
Restart: `cd backend && uv run uvicorn andaaz.api:app --port 8000` and confirm `curl http://127.0.0.1:8000/api/health` shows gemini / s3 / dynamodb / aws.

### 2c. Process the video
- **Web:** open http://127.0.0.1:8000 (after `npm run build` in `frontend/`) > choose the video > fill cook name, dish, servings, and "your katori ≈ ml" (measure it once with water) > tick the consent box > **Make the recipe**. Watch the progress bar fill (upload goes straight to S3).
- **Or CLI:** `uv run python -m andaaz.cli run /path/to/halwa.mp4 --dish "Gajar ka halwa" --cook Dadi --servings 4`

**Expect:** 2–6 minutes, then the recipe id is in the page address (`#/recipe/<id>`) or printed by the CLI. Check the backend log for the Transcribe speaker-label line (see SETUP_GUIDE Part 7) and note which happened.

### 2d. Review like a cook
1. Open the **Ask Dadi** tab. Show each question (frame + timestamp) to the cook. Tap Less / About right / More / Don't know, or type her words ("do chammach") for amounts.
2. Open the **Recipe** tab. For each ingredient click a "▶ mm:ss" link: the video should jump to the moment. For each "until" step, tap Done: is that what the cook calls done? If a number is wrong, that is a result to report, not hide.
3. Note anything odd (wrong ingredient, missing step) in a scratch file. Send me the log lines and I can fix code issues quickly.

### 2e. Baseline comparison (for the judges)
```bash
uv run python -m andaaz.cli baseline <id>   # uses MODEL from .env (gemini or nova)
```
Writes `eval/results/baseline-<id>.md`: one-shot LLM amounts side by side with ours (range, provenance, timestamp). Open it; you will show it in the video.

### 2f. Mini-eval numbers
1. `cp ../eval/labels/example.yaml ../eval/labels/<id>.yaml`
2. Edit: for each ingredient `confirmed`, `wrong` or `unsure` (as judged by the cook); for each step number that has a done frame, `correct`, `wrong` or `unsure`.
3. ```bash
   uv run python -m andaaz.cli score <id> --labels ../eval/labels/<id>.yaml
   ```
4. Copy the three numbers (quantities confirmed %, done-frames correct %, questions asked) into the results table in `WRITEUP.md`. **Report them as measured, even if modest.** Repeat with a second video if time allows.

### 2g. Private mode check
Upload (or re-run) with **Private mode** ticked. The recipe header shows 🔒 "Private mode (Amazon Nova)". In the AWS console, Bedrock shows invocations; nothing goes to Gemini (also enforced by a test).

### 2h. Save a replay (safety net for the live demo)
Everything from the run you want to demo is already in `var/replay/halwa` (model replies, one JSON per call). To use it, edit `.env`:
```
MODEL=replay
REPLAY_DIR=var/replay/halwa
```
Restart, process **the same video again**. It runs the real S3 + Transcribe + DynamoDB path with the recorded model answers, so the demo does not depend on Gemini being up. Use the replay run only if the same video gives the same transcript (steps line up); if the result looks different from your recorded run, record again with `MODEL=gemini` and `RECORD_DIR` and use that run. Chat answers in cook mode are not recorded and fall back to the step's own look-for hints.

---

## Run 3: demo recording (≤ 3:00)
### Before you press record (10 minutes)
- [ ] Backend running, health check OK; browser at 127.0.0.1:8000 (or your Amplify URL).
- [ ] A **finished** recipe for the real video already exists (so you don't wait on the processing time), and a second video ready to upload live if you want to show the progress bar. Cut the waiting in editing.
- [ ] AWS console tabs open and logged in, region us-east-1: **S3** bucket (folders `raw/`, `work/`, `clips/`), **Transcribe** > Transcription jobs (the finished job, languages hi-IN + en-IN), **DynamoDB** > `andaaz-recipes` > Explore items, **Bedrock** (Private mode run), **Amplify** app page. Hide the account id and any email from the screen.
- [ ] Baseline file `eval/results/baseline-<id>.md` open in a viewer.
- [ ] Phone/browser in a narrow window for the "phone" feel; notifications off; screen at 1080p.
- [ ] Do a full dry run once with a stopwatch.

### Script
| Time | Show | Say (short) |
| --- | --- | --- |
| 0:00–0:20 | Clip of the cook: "thoda sa ghee… jab tak rang na badal jaaye." Then the text "Kitna? Kab tak?" | Grandparents cook by feel. A video keeps it, but a first-timer still can't tell how much "thoda sa" is or when "done" is. |
| 0:20–0:45 | Home page: consent box, upload the video; progress stages. Then AWS tabs: S3 object, Transcribe job (hi-IN + en-IN), DynamoDB item | Upload goes straight to a private S3 bucket. Amazon Transcribe hears Hindi and English together. The recipe is stored in DynamoDB. |
| 0:45–1:30 | Recipe card: the "thoda sa ghee" ingredient: range + 👁 seen + quote, tap ▶ 04:12 so the video jumps. Then a "jab tak" step: Start → Done pair, tap Done to play the loop | Every vague word becomes an honest range with proof from the exact moment. "Jab tak" is checked through the end of the step, so the done look is the one that appears minutes later. |
| 1:30–1:55 | `baseline-<id>.md` next to the card for the same 3 ingredients | One-shot LLM: "2 tbsp ghee", no evidence. Andaaz Se: "30–45 ml, seen at 04:12". |
| 1:55–2:15 | Ask Dadi: answer one question; ingredient turns ✅ Dadi's answer. Re-upload or open a Private-mode recipe: 🔒 badge; Bedrock tab | Anything uncertain is a question, not a guess. Private mode uses only Amazon Nova. |
| 2:15–2:45 | Architecture slide (S3, Transcribe, Strands Agents, Gemini/Nova, DynamoDB, Amplify) and a flash of `andaaz/models.py` (Strands) | Built on AWS: S3, Transcribe, Strands, Bedrock, DynamoDB, Amplify. |
| 2:45–3:00 | Cook mode with timer and Hindi toggle | Family recipes saved before they are lost. Next: more languages. |

Must be visible somewhere in the video (hackathon rule): the **AWS console** (S3, Transcribe, DynamoDB) and the **Strands code**.

### After recording
1. Edit down to **under 3:00**; export 1080p.
2. YouTube > Upload > **Unlisted** (or public). Add the repo link in the description.
3. **Open the link in a private/incognito window while logged out** and confirm it plays.
4. Paste the link into `WRITEUP.md` (top line), commit to a `docs/` branch, push.
5. Submit: repo URL, WRITEUP, video link on the hackathon form (rules: https://www.wemakedevs.org/aws/rules). Aim for 9:30 PM IST; the hard deadline is 11:59 PM IST.

### If something fails during the demo
| Problem | Fallback |
| --- | --- |
| Gemini rate limit or outage | Set `MODEL=nova` and restart, or use the replay (`MODEL=replay`, Run 2h) |
| Transcribe slow | Show the already finished job; cut the wait in editing |
| Upload fails (CORS) | Stack `AllowedOrigin` must equal the page origin; or use the CLI `run` and show the result page |
| Amplify page can't reach the backend | Present from http://127.0.0.1:8000 and only show the Amplify console tab |
| Live run looks wrong | Use the recorded good run; never show an unreviewed run |

### After the demo: reset data
Delete a test recipe with the **Delete recipe and video** button (removes the S3 objects and DynamoDB items), or clear everything later with the clean-up steps in SETUP_GUIDE Part 9.
