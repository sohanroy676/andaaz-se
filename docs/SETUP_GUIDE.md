# Andaaz Se: full setup guide

Do these once, in order. Each part ends with a **check** so you know it worked before moving on. Region for everything: **us-east-1 (N. Virginia)**. Never paste keys into the repo or into chat; they live only in `.env` (gitignored).

Time needed: about 60–90 minutes the first time. Parts 1–4 are required for the real run; Part 8 (Amplify) is optional.

| Part | What | Needed for |
| --- | --- | --- |
| 0 | Tools on your computer | everything |
| 1 | AWS account, student verification, budget | hackathon rule |
| 2 | AWS login on your computer (CLI) | S3, DynamoDB, Transcribe, Bedrock |
| 3 | Deploy bucket + tables + budget alert | real storage |
| 4 | Bedrock Nova 2 Lite access | Private mode, fallback |
| 5 | Transcribe custom vocabularies | better Hindi kitchen words |
| 6 | Gemini API key | default vision model |
| 7 | `.env` file and first check | running the app |
| 8 | Amplify Hosting (optional) | public web URL |
| 9 | Clean-up and costs | avoid surprises |

---

## 0. Tools on your computer
Install, then check each version.

| Tool | Install | Check |
| --- | --- | --- |
| Git | https://git-scm.com | `git --version` |
| Python 3.12+ and **uv** | https://docs.astral.sh/uv/getting-started/installation/ | `uv --version` |
| Node 22 | https://nodejs.org (LTS 22) | `node -v` |
| ffmpeg | macOS `brew install ffmpeg` · Windows `winget install Gyan.FFmpeg` · Ubuntu `sudo apt install ffmpeg` | `ffmpeg -version` and `ffprobe -version` |
| AWS CLI v2 | https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html | `aws --version` |

Get the code and install it:
```bash
git clone https://github.com/sohanroy676/andaaz-se.git
cd andaaz-se
cd backend && uv sync && cd ..
cd frontend && npm ci && cd ..
cp .env.example .env        # Windows PowerShell: Copy-Item .env.example .env
```
**Check:** `cd backend && uv run pytest -q` ends with all dots (about 2 minutes, no keys needed).

---

## 1. AWS account, student status, budget alert
1. **Create the account** at https://aws.amazon.com (Free plan gives credits). Sign in as the root user once, turn on **MFA** (Account name > Security credentials).
2. **Student verification (mandatory for the hackathon):** go to https://builder.aws.com , sign in with the same account, and complete student verification. Keep the confirmation email.
3. **Budget alert (do this before anything else):** Console search "Budgets" > **Create budget** > *Use a template* > **Monthly cost budget** > amount **5** USD > add your email > Create. (Part 3 also creates one; a duplicate is harmless. Delete one if you prefer.)
4. **Console region:** top-right region selector > **US East (N. Virginia) us-east-1**. Keep it there for every console step below.

**Check:** Budgets page lists your $5 budget; Builder Center shows you as verified.

---

## 2. Log in from your computer (AWS CLI)
Use an IAM user, not root.

1. Console > **IAM** > Users > **Create user** `andaaz-dev` (no console access needed).
2. Permissions > *Attach policies directly* > tick **AdministratorAccess** (simplest for a 1-day hackathon; delete the user afterwards). Create user.
3. Open the user > **Security credentials** > **Create access key** > use case **Command Line Interface** > create. Copy the key id and secret now (shown once).
4. In a terminal:
   ```bash
   aws configure
   # AWS Access Key ID:     <paste>
   # AWS Secret Access Key: <paste>
   # Default region name:   us-east-1
   # Default output format: json
   ```
**Check:** `aws sts get-caller-identity` prints your account id and `andaaz-dev`.

(Stored in `~/.aws/credentials`, outside the repo. The app reads them through boto3's normal chain.)

---

## 3. Deploy the bucket, tables and budget
One CloudFormation stack from `backend/template.yaml`: a private S3 bucket (public access blocked, CORS for browser uploads, raw videos expire after 30 days), DynamoDB tables `andaaz-jobs` and `andaaz-recipes`, and a $5 budget alert.

```bash
cd backend
aws cloudformation deploy --region us-east-1 \
  --template-file template.yaml --stack-name andaaz \
  --parameter-overrides AlertEmail=YOUR_EMAIL AllowedOrigin=http://localhost:5173
aws cloudformation describe-stacks --region us-east-1 --stack-name andaaz \
  --query "Stacks[0].Outputs" --output table
```
Copy the **BucketName** value. Put it in `.env`:
```
S3_BUCKET=<BucketName>
```
If the deploy fails on the budget resource, delete the `MonthlyBudget` block from `template.yaml` (you already made one in Part 1) and run it again. A confirmation email from Budgets may arrive; confirm it.

**Check:** console > S3 shows the bucket; DynamoDB > Tables shows both tables (status Active).

When you get an Amplify URL later, redeploy with `AllowedOrigin=https://YOUR-AMPLIFY-URL` (same command).

---

## 4. Bedrock: Nova 2 Lite
Nova 2 Lite is the Private-mode model and the fallback when Gemini fails. The app uses the US inference profile `us.amazon.nova-2-lite-v1:0` (already the default in `.env.example`).

1. Console > **Amazon Bedrock** (region us-east-1) > left menu **Model access** (under *Bedrock configurations*). If the page exists: **Enable specific models** > tick **Nova 2 Lite** (or "Nova" family) > Next > **Submit** > wait for **Access granted**. If your console has no Model access page, AWS has enabled serverless models for you automatically; go straight to the check.
2. If you see a use-case form for a provider, fill it in; Amazon's own Nova models normally need none.

**Check** (copy exactly; prints a short reply):
```bash
aws bedrock-runtime converse --region us-east-1 \
  --model-id us.amazon.nova-2-lite-v1:0 \
  --messages '[{"role":"user","content":[{"text":"Say hi in Hindi"}]}]' \
  --query "output.message.content[0].text" --output text
```
Errors: `AccessDeniedException` = access not enabled or IAM missing `bedrock:InvokeModel` (AdministratorAccess has it); `ValidationException ... on-demand throughput` = you used the bare model id instead of the `us.` profile id.

---

## 5. Transcribe custom vocabularies (recommended)
They teach Transcribe words like *ghee, elaichi, khoya, kadhai*. Hindi (hi-IN) vocabularies accept **only Devanagari** letters; English (en-IN) only Roman. The files are ready in `backend/andaaz/lexicon/`:
- `vocab-hi.txt` (Devanagari, one word per line)
- `vocab-en.txt` (Roman, one word per line)

**Console (most reliable for Devanagari):**
1. Console > **Amazon Transcribe** > **Custom vocabularies** > **Create vocabulary**.
2. Name `andaaz-hi`, Language **Hindi, India (hi-IN)**, Vocabulary input **Upload file** > pick `vocab-hi.txt` > Create.
3. Again: Name `andaaz-en`, Language **English, India (en-IN)**, file `vocab-en.txt`.
4. Wait until both show **Ready** (a minute or two).

Put the names in `.env`:
```
TRANSCRIBE_VOCAB_HI=andaaz-hi
TRANSCRIBE_VOCAB_EN=andaaz-en
```
If a vocabulary shows **Failed**, open it and read the failure reason (usually one disallowed character). Delete the offending line and recreate it. You can also skip vocabularies entirely: leave both variables empty and the app still works.

---

## 6. Gemini API key (default vision model)
1. Open https://aistudio.google.com/apikey , sign in with a Google account, **Create API key** (create in a new project if asked).
2. Put it in `.env`: `GEMINI_API_KEY=<key>`
3. Free-tier limits are shown at https://aistudio.google.com/rate-limit (they differ per model and change; our app uses at most 12 vision calls per video and retries with backoff, then falls back to Nova).
4. Privacy: free-tier content may be used by Google to improve products. That is why **Private mode** (Nova only) exists. Only use consented videos.

**Check:**
```bash
curl -s "https://generativelanguage.googleapis.com/v1beta/models?key=$GEMINI_API_KEY" | head -c 200
```
(PowerShell: use `curl.exe` and the key literally.) A JSON list of models means the key works.

---

## 7. The `.env` file and the first real check
Edit `.env` in the repo root (it is read from `backend/` or the root). For real services:

```
STORAGE=s3
DB=dynamodb
TRANSCRIBE=aws
MODEL=gemini                # or nova if Gemini is unavailable
NOVA_FALLBACK=true          # use Bedrock when Gemini fails
AWS_REGION=us-east-1
S3_BUCKET=<BucketName from Part 3>
TRANSCRIBE_VOCAB_HI=andaaz-hi
TRANSCRIBE_VOCAB_EN=andaaz-en
GEMINI_API_KEY=<key>
```
Leave `DDB_*`, `BEDROCK_MODEL_ID`, `MAX_VISION_CALLS=12`, `MAX_VIDEO_MINUTES=15` as they are.

Start the backend and look at its health:
```bash
cd backend
uv run uvicorn andaaz.api:app --port 8000
# in another terminal:
curl http://127.0.0.1:8000/api/health
```
**Check:** the JSON shows `"model":"gemini","storage":"s3","db":"dynamodb","transcribe":"aws"`.

Now follow [DEMO_RUN_GUIDE.md](DEMO_RUN_GUIDE.md) to run a real video.

Things to look at on the first real run (log lines in the backend terminal):
- `Transcribe rejected speaker labels with language ID; retrying without` = AWS does not allow speaker labels with multi-language ID. Expected possibility, handled automatically. Write the result in `memory-bank/activeContext.md`.
- If speech is short or silent you get "Transcribe heard no words". Multi-language ID needs at least 30 seconds of speech.

---

## 8. Amplify Hosting (optional, for a public URL)
The frontend is static. The **backend stays on your laptop** (ADR 0001), so the hosted page needs an HTTPS address for it.

1. **Backend URL over HTTPS.** Browsers block an https page calling plain http. Easiest free way: a Cloudflare quick tunnel.
   - Install `cloudflared` (https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/).
   - With the backend running on port 8000: `cloudflared tunnel --url http://127.0.0.1:8000`
   - Copy the printed `https://something.trycloudflare.com` address. It changes each time you restart the tunnel.
2. **Allow the origin.** In `.env` add (use your Amplify URL once you have it):
   ```
   CORS_ORIGINS=["https://main.XXXX.amplifyapp.com","http://localhost:5173"]
   ```
   Restart the backend after any `.env` change.
3. **Create the Amplify app.** Console > **AWS Amplify** > **Create new app** > **GitHub** > authorize > pick `sohanroy676/andaaz-se` and branch `main` > tick **My app is a monorepo** and enter `frontend` > Next.
4. Build settings: the repo's `amplify.yml` is picked up automatically (app root `frontend`, `npm ci`, `npm run build`, output `dist`).
5. **Environment variables** (Hosting > Environment variables > Manage variables):
   - `AMPLIFY_MONOREPO_APP_ROOT` = `frontend` (Amplify sets it when you tick monorepo; add it if missing)
   - `VITE_API_BASE` = your `https://....trycloudflare.com` address (no trailing slash)
6. **Save and deploy**. Open the `https://main.XXXX.amplifyapp.com` URL when the build is green.
7. Redeploy the stack from Part 3 with `AllowedOrigin=https://main.XXXX.amplifyapp.com` (so the browser may PUT videos to S3).
8. Any time the tunnel address changes: update `VITE_API_BASE` in Amplify and redeploy the app (Vite bakes it in at build time).

**Check:** the Amplify page loads, "Try the demo video" works, and the browser network tab shows calls to your tunnel address.

Simpler fallback (no Amplify, no tunnel): run `npm run build` in `frontend/`, then the backend serves the built app itself at http://127.0.0.1:8000. For the demo video you can show the Amplify console and URL even if you present from localhost.

---

## 9. Costs and clean-up
- Transcribe about $0.024 per audio minute; a 5-minute video is about $0.12. Bedrock Nova 2 Lite is cents per run. DynamoDB and S3 here are negligible. Gemini free tier is $0.
- Watch Billing > Bills and the $5 alert.
- After the hackathon: `aws cloudformation delete-stack --stack-name andaaz` (empty the bucket first: `aws s3 rm s3://BUCKET --recursive`), delete the Amplify app, the IAM user `andaaz-dev` and its access key, and the Gemini key.

## Troubleshooting
| Symptom | Fix |
| --- | --- |
| `NoCredentialsError` | Re-run `aws configure`; check `aws sts get-caller-identity` |
| Upload to S3 fails in the browser (CORS) | `AllowedOrigin` in the stack must equal the page's origin exactly (scheme + host, no slash); redeploy the stack |
| `ModelError: GEMINI_API_KEY is not set` | Key missing in `.env`; restart backend |
| Gemini 429 | Free-tier limit; app retries then falls back to Nova. Wait a minute or set `MODEL=nova` |
| Transcribe job FAILED / vocabulary not found | Vocabulary must be **Ready** and in us-east-1; or empty the two vocab variables |
| "The video has no sound" / "limit is 15 min" | Ingest checks; use a shorter file with audio |
| Anything else | Backend terminal log shows the stage; the job page shows the error with a Retry button (resumes from the saved stage) |
