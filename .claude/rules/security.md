# Security and Privacy Rules

- Never hardcode API keys, tokens or AWS credentials. Use `.env` (loaded in `settings.py`); `.env.example` lists names only. This repo is public, so a leaked key is leaked for good: scan every diff for `key=`, `token=`, `AKIA`, `AIza` before committing.
- The S3 bucket is private. Serve media only through short-lived presigned URLs. Presigned PUT URLs must pin the key and content type.
- Videos show real people. Process only with the cook's consent (checkbox at upload). Never commit videos, frames or transcripts; `samples/` is gitignored.
- Private mode (`private_mode=true`) must send nothing to Gemini, because its free tier lets Google use the data to improve products. Add a test whenever a code path can reach a model.
- Never log transcripts, frames or presigned URLs.
- Validate uploads: allowed extensions, size cap (1 GB), duration cap (`MAX_VIDEO_MINUTES`). Never build shell commands from user-provided names; pass ffmpeg arguments as a list and use generated job ids for paths.
- Check a new dependency is a real, maintained package before installing it. Record anything not written by the team, with its licence, in `CREDITS.md`.
