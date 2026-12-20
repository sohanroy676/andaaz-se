# Architecture

Full detail and rationale: `docs/design.md`. This file is the quick map.

## Folder tree
```
andaaz-se/
  backend/
    pyproject.toml
    andaaz/
      api.py  models.py  schemas.py  settings.py   # FastAPI app; model routing (Strands); Pydantic Recipe schema
      storage.py  db.py                             # local or S3 blobs; local JSON or DynamoDB records
      cli.py  evaluation.py  demo/                  # CLI (run, demo, answer, baseline, score); mini-eval; synthetic demo
      pipeline/
        ingest.py       # ffmpeg: 720p constant-fps video, denoised 16 kHz audio, scene cuts, blur scores
        transcribe.py   # Amazon Transcribe batch job (en-IN + hi-IN), word timestamps
        utterances.py   # split, merge unfinished clauses, LLM cue labels
        timeline.py     # steps, parallel tracks, open "until" conditions, recording cuts
        windows.py      # evidence window per cue type, motion and sharpness scoring
        vision.py       # one batched call per step (Gemini, fallback Nova)
        agent.py        # Strands recipe agent, structured output
        validate.py     # schema and rule checks, questions, safety notes
        clips.py        # 4 s cue clips and before/done thumbnails
        revise.py       # Ask Dadi answers (deterministic)
        runner.py       # runs stages, saves each output under work/{job}/, resumes
      lexicon/          # units, ingredients, triggers, safety YAML + vocab-hi.txt (Devanagari) and vocab-en.txt (Roman)
      prompts/          # utterances.md, vision_step.md, recipe.md
    tests/{unit,pipeline,fixtures}/
    template.yaml       # CloudFormation: private bucket, Jobs/Recipes tables, $5 budget
  frontend/             # Vite + React + TS + Tailwind; Amplify Hosting
  eval/                 # one-shot baseline vs ours; mini-eval numbers
  samples/              # local consented videos, gitignored
  docs/{design.md,research.md,adr/}
```

## Flow
upload (presigned PUT to S3) → ingest → Transcribe → utterance labels → timeline → evidence windows → vision per step → recipe agent → validate → clips → DynamoDB `NEEDS_REVIEW` → Ask Dadi answers → agent revise → `READY`.

## Data
- DynamoDB `Jobs`: `job_id, stage, error, video_key, private_mode, recipe_id`. `Recipes`: title, cook, servings, prerequisites, ingredients (qty range, provenance, evidence_ts, confidence), steps (quote, look_for, minutes, thumbs, clip), questions, warnings.
- S3 prefixes: `raw/`, `work/` (transcript, frames, intermediate JSON per stage), `clips/`. Each stage writes its output so a stage can be rerun alone.
