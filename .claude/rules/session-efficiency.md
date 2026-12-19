# Session Efficiency

- Do not re-read files already in context. Read only what the task needs; prefer grep or glob to opening large files.
- `projectBrief.md`, `activeContext.md` and `progress.md` load at session start; read other memory-bank files on demand.
- Never read `.env`, `samples/` or `var/`.
- After finishing a feature, update `memory-bank/progress.md` and `activeContext.md`, then start a fresh session for the next one.
- The deadline is fixed. Build the thin end-to-end path first and follow the cut order in `ROADMAP.md` instead of polishing one stage.
