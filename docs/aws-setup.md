# Running with real AWS and models

Everything defaults to offline (ADR 0005). Switch on one integration at a time.

## 1. AWS account (us-east-1)
1. Verify student status on AWS Builder Center (mandatory for the hackathon).
2. Configure credentials for boto3 (`aws configure` or SSO). Never put keys in the repo.
3. Create the bucket, tables and the $5 budget alert:
   ```bash
   cd backend
   aws cloudformation deploy --region us-east-1 --template-file template.yaml --stack-name andaaz \
     --parameter-overrides AlertEmail=<your email> AllowedOrigin=http://localhost:5173
   aws cloudformation describe-stacks --stack-name andaaz --query "Stacks[0].Outputs"
   ```
4. In `.env`: `STORAGE=s3`, `S3_BUCKET=<output>`, `DB=dynamodb`.

## 2. Amazon Transcribe
1. Optional custom vocabulary (helps with ghee, elaichi, khoya...):
   ```bash
   aws transcribe create-vocabulary --region us-east-1 --vocabulary-name andaaz-hi \
     --language-code hi-IN --phrases $(paste -sd' ' andaaz/lexicon/vocab.txt)
   ```
   Then `TRANSCRIBE_VOCAB_HI=andaaz-hi`.
2. `.env`: `TRANSCRIBE=aws` (needs `STORAGE=s3`).
3. Open question to check on the first real video: does Transcribe accept speaker labels together with multi-language ID? The code tries with speaker labels and retries without them if the job is rejected (`pipeline/transcribe.py`); the log line "retrying without" tells you which happened. Record the answer in `memory-bank/activeContext.md`.

## 3. Models
- Gemini: get a key in Google AI Studio, then `MODEL=gemini`, `GEMINI_API_KEY=...`. Free-tier data may be used by Google, which is why Private mode exists.
- Nova 2 Lite: enable model access in the Bedrock console (us-east-1). `MODEL=nova` uses it for everything; Private mode always uses it.
- Budget: at most `MAX_VISION_CALLS=12` vision calls per video.

## 4. A safe demo
Record a good run, then replay it so the demo does not depend on a free tier:
```bash
RECORD_DIR=var/replay/halwa uv run python -m andaaz.cli run ../samples/halwa.mp4 --dish "Gajar ka halwa"
MODEL=replay REPLAY_DIR=var/replay/halwa uv run python -m andaaz.cli run ../samples/halwa.mp4 --dish "Gajar ka halwa"
```

## 5. Web app on Amplify
1. Amplify console > New app > GitHub > this repo; it picks up `amplify.yml` (app root `frontend/`).
2. Environment variable `VITE_API_BASE` = the URL where the backend runs (for the demo: the laptop through a tunnel, or a Lambda Function URL if deployed).
3. Add the Amplify URL to `CORS_ORIGINS` in `.env` (JSON list) and to the bucket's `AllowedOrigin`.

## 6. What to show in the demo video
S3 objects under `raw/`, `work/`, `clips/`; the Transcribe job with hi-IN and en-IN detected; the DynamoDB items; a Private-mode run (Bedrock); the Amplify URL; the Strands code in `andaaz/models.py`.
