# Andaaz Se: demo without AWS (only a Gemini key)

Use this before your AWS account is ready, or to show someone the app on any computer. Nothing here touches AWS: files and records are kept in a local folder (`backend/var/`), speech is turned into text by **Whisper on your computer**, and Gemini labels the sentences, looks at the frames and writes the wording.

What you can and cannot do:

| | No-AWS run | Final submission run |
| --- | --- | --- |
| Whole app: upload, Ask Dadi, recipe card, cook mode, Hindi toggle, serving scaler, baseline comparison, mini-eval | Yes | Yes |
| Speech to text | Whisper on your computer (word-level times, no speaker labels) | Amazon Transcribe (word-level times, speaker labels) |
| Storage and database | local folder | S3 and DynamoDB |
| Private mode (Nova only) | **No** (needs AWS Bedrock) | Yes |
| Counts as "built on AWS" for the hackathon | Yes, through Strands Agents (AWS open source); show it in the video | Yes |

This is the setup used for the submission. [SETUP_GUIDE.md](SETUP_GUIDE.md) is optional, for adding AWS cloud services.

Privacy: the free Gemini tier may use what you send to improve Google products. Only use a video whose cook agreed to it. The sample in Run A has no real person.

Time: Run A about 10 minutes, Run B about 20 minutes plus the video's processing time (about 2–6 minutes).

---

## Step 0. Install the tools (once)
| Tool | Install | Check it works |
| --- | --- | --- |
| Git | https://git-scm.com | `git --version` |
| uv (installs Python for you) | https://docs.astral.sh/uv/getting-started/installation/ | `uv --version` |
| Node 22 | https://nodejs.org (LTS) | `node -v` |
| ffmpeg | macOS: `brew install ffmpeg` · Windows: `winget install Gyan.FFmpeg` (then open a new terminal) · Ubuntu: `sudo apt install ffmpeg` | `ffmpeg -version` and `ffprobe -version` both print a version |

## Step 1. Get the code and install
```bash
git clone https://github.com/sohanroy676/andaaz-se.git
cd andaaz-se
cd backend
uv sync
cd ../frontend
npm ci
npm run build
cd ..
```
`npm run build` makes the web app that the backend then serves itself, so you only need one running program.

## Step 2. Create the `.env` file
In the `andaaz-se` folder (the repo root), copy the example:
- macOS / Linux / Git Bash: `cp .env.example .env`
- Windows PowerShell: `Copy-Item .env.example .env`

Open `.env` in any text editor and set **exactly these lines** (replace the key; keep everything else as it is):
```
STORAGE=local
DB=local
TRANSCRIBE=whisper
MODEL=gemini
NOVA_FALLBACK=false
GEMINI_API_KEY=PASTE_YOUR_KEY_HERE
GEMINI_MODEL=gemini-3.5-flash-lite
```
If your `.env` has a `PUBLIC_BASE_URL` line, delete it.
No quotes, no spaces around `=`. `.env` is never committed to git. Do not post the key anywhere.

Check the key works (optional but quick). macOS / Linux / Git Bash:
```bash
curl -s "https://generativelanguage.googleapis.com/v1beta/models?key=PASTE_YOUR_KEY_HERE" | head -c 300
```
Windows PowerShell: `curl.exe -s "https://generativelanguage.googleapis.com/v1beta/models?key=PASTE_YOUR_KEY_HERE"`. A list of models means it works; `API key not valid` means copy the key again from https://aistudio.google.com/apikey.

## Step 3. Start the app
```bash
cd backend
uv run uvicorn andaaz.api:app --port 8000
```
Leave this terminal open (it prints the log). In a second terminal check it:
```bash
curl http://127.0.0.1:8000/api/health
```
It should show `"model":"gemini","storage":"local","db":"local","transcribe":"whisper"`. Open **http://127.0.0.1:8000** in Chrome. To stop, press `Ctrl+C` in the first terminal. After editing `.env`, stop and start again.

---

## Run A. Built-in sample (about 5 minutes)
A generated test video (coloured frames and a tone) with a scripted Hinglish transcript. It uses the stored transcript, so Gemini is only asked to look at frames and write the wording. It proves the app works; the pictures are plain colours, so don't judge recognition from it.

1. On the home page click **Try the demo video**.
2. Watch the five stages (Listening, Understanding, Finding andaaz moments, Watching, Writing). It ends on the **Ask Dadi** tab after about a minute.
3. On a question card tap **About right**. It turns into a tick.
4. Click **See the recipe →**. Check:
   - Ingredients show **ranges** (e.g. "ghee 15–45 ml") with badges 🗣 said / 👁 seen / 🧠 inferred and a **▶ 00:12** link that jumps the video.
   - Steps show a Start and a Done picture; tap Done to play a 4-second clip.
   - Step 2 says "Time unknown, go by look" (the sample has a recording cut there).
   - **हिंदी** switches the text; **Servings +/−** scales amounts, and spices say "not scaled, add to taste".
   - **Cook mode** shows one step at a time with Read aloud.
5. Command-line version of the same run: `cd backend && uv run python -m andaaz.cli demo`.

If Gemini is busy (error "429" or "quota") the app retries and the recipe still appears with its built-in wording. Wait a minute and try again if a step fails.

---

## Run B. Your own cooking video (about 20 minutes)
### B1. The video
- Phone on a stand, **landscape**, the pan in frame, the cook talking in Hindi/English while cooking. 2 to 8 minutes. At least one "thoda sa ..." and one "jab tak ...".
- The cook must agree to be recorded and processed.
- At most 15 minutes and 1 GB. MP4 or MOV are best. Keep it out of the git folder (or in `samples/`, which is ignored).

### B2. Process it
1. Open http://127.0.0.1:8000.
2. **Choose file** > pick the video.
3. Fill: cook's name, dish (e.g. "Gajar ka halwa"), servings, and **your katori ≈ ml** (fill a katori with water and measure once; it makes "ek katori" exact).
4. Leave **Private mode** unticked (it needs AWS; if ticked, the run stops with a clear message).
5. Tick the **consent** box and click **Make the recipe**.
6. Wait for the stages (about 2 to 6 minutes). If it fails, the page shows the error and a **Retry** button; Retry continues from the last finished stage.

Command-line version (no browser): `cd backend && uv run python -m andaaz.cli run /full/path/to/video.mp4 --dish "Gajar ka halwa" --cook Dadi --servings 4`.

### B3. Review it like the cook would
1. **Ask Dadi** tab: show each question (the frame and its time) to the cook. Tap Less / About right / More / Don't know, or type her words ("do chammach").
2. **Recipe** tab: click a **▶ mm:ss** link next to an ingredient. The video must jump to the moment she said it. For each "until" step, tap Done: is that what she calls done?
3. Anything wrong is a real result. Write it down; do not hide it.

### B4. Comparison and numbers (for the writeup)
The recipe id is in the page address: `http://127.0.0.1:8000/#/recipe/THIS_PART`.
```bash
cd backend
uv run python -m andaaz.cli baseline THIS_PART
```
Writes `eval/results/baseline-THIS_PART.md`: the one-shot Gemini answer next to ours (range, provenance, timestamp). Open it.

Then the mini-eval:
```bash
cp ../eval/labels/example.yaml ../eval/labels/THIS_PART.yaml
```
Edit that file: for each ingredient write `confirmed`, `wrong` or `unsure` (as judged by the cook), and for each "until" step number `correct`, `wrong` or `unsure`. Then:
```bash
uv run python -m andaaz.cli score THIS_PART --labels ../eval/labels/THIS_PART.yaml
```
It prints the three numbers for `WRITEUP.md`. Note in the writeup that this run used Gemini transcription, or redo it later with Amazon Transcribe.

---

## Speech to text with Whisper
- Runs on your computer: free, no daily limit, and the audio is not sent anywhere. The first run downloads the model (about 3 GB).
- Uses an NVIDIA GPU if there is one, otherwise the processor (much slower). Settings: `WHISPER_MODEL=large-v3`, `WHISPER_DEVICE=auto`, `WHISPER_LANGUAGE=hi`.
- It does not say who is speaking, so questions from the person filming are picked out from the words.
- To use Gemini for speech instead, set `TRANSCRIBE=gemini` (times are then only per phrase).

## Gemini limits
The free tier allows a limited number of requests a day; check yours at https://aistudio.google.com/rate-limit. One video takes about 8 to 15 or more. When the limit is reached, a recipe can still appear, built without the model: check the terminal for warnings before trusting it.

## Troubleshooting
| Message or symptom | Fix |
| --- | --- |
| `ffmpeg` / `ffprobe` not found | Install ffmpeg (Step 0), open a **new** terminal |
| `GEMINI_API_KEY is not set` | Key line missing or the file isn't named exactly `.env` in the repo root; restart the backend |
| `Whisper transcription failed` | Set `WHISPER_DEVICE=cpu` and restart, or update the NVIDIA driver |
| `Whisper heard no words` | Audio too quiet or silent; try a clearer recording |
| `Video is N min; the limit is 15 min` | Trim the video |
| Page blank at http://127.0.0.1:8000 | Run `npm run build` in `frontend/` (Step 1) and restart the backend |
| Port 8000 busy | Use `--port 8001` and open that address |
| Want a clean slate | Stop the backend and delete the `backend/var` folder |

## Moving to the real setup later
Nothing to redo. When AWS is ready, follow [SETUP_GUIDE.md](SETUP_GUIDE.md) and change four lines in `.env` (`STORAGE=s3`, `DB=dynamodb`, `TRANSCRIBE=aws`, plus `S3_BUCKET=...`). Then [DEMO_RUN_GUIDE.md](DEMO_RUN_GUIDE.md) for the recording.
