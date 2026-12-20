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

## Run 3: demo recording (≤ 3:00), Strands Agents with S3 and DynamoDB
The rules: the video must **show** where AWS fits (naming it in the writeup is not enough). Here that is Strands Agents, Amazon S3 and DynamoDB.

### Before recording
- [ ] App running (`uv run uvicorn andaaz.api:app --port 8000` from `backend/`), health check shows `"model":"gemini","storage":"s3","db":"dynamodb"`.
- [ ] A finished recipe from a consented video is open (this uses no Gemini quota). The cook agreed to appear in a public video.
- [ ] Editor open at `backend/andaaz/models.py` (`StrandsModel.structured`) and `backend/andaaz/pipeline/agent.py` (the three `@tool` functions).
- [ ] A terminal showing lines like `Strands Agents: labels with gemini-...` and `Strands tool call: ...` from a real run. Hide keys, email and `.env`.
- [ ] AWS console tabs in us-east-1: the S3 bucket and the DynamoDB `andaaz-recipes` items. Hide the account id.

### Script
| Time | Show | Say |
| --- | --- | --- |
| 0:00-0:20 | The cook saying "thoda sa..." and "jab tak..." | Home cooks measure by feel. A first-timer can't tell how much, or until when. |
| 0:20-0:40 | Home page, upload, progress stages | Upload a video. Speech is transcribed on this computer. |
| 0:40-1:20 | Press play on the recipe page: words light up and the current step follows. Then a range with its badge, tap its time link, a Start and Done pair | The recipe follows the video. Every vague word gets an honest range and the moment that proves it. |
| 1:20-1:40 | Ask Dadi: answer one question, the ingredient updates | When unsure, it asks. |
| 1:40-2:30 | S3 bucket, DynamoDB item, terminal `Strands` lines, then `models.py` and `agent.py` | The video and clips sit in a private S3 bucket, the recipe in DynamoDB. Strands Agents, AWS's open-source framework, labels the sentences, looks at each step's frames, and runs the recipe agent with three tools. |
| 2:30-3:00 | Cook mode, Hindi toggle | Family recipes, saved for the next cook. |

### After recording
Keep it under 3:00, upload to YouTube (public or unlisted), check the link while signed out, add it to `WRITEUP.md`, then submit the repo, writeup and video before midnight IST.
