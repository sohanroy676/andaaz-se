# Self-Review Before Committing

Re-read the diff as a strict reviewer and check:

- Secrets or personal data in code, fixtures or logs.
- A quantity emitted without range, provenance or evidence timestamp.
- An LLM call inside a deterministic stage, or a model call that bypasses `models.py`.
- A fixed frame window instead of the cue-type windows.
- Silent failures: a model returning bad JSON, a missing frame, a Transcribe error. Each must surface as a job error or a question, not an empty field.
- Inline prompts or lexicon entries that belong in `prompts/` or `lexicon/`.
- Dead code, leftover prints, unused imports.

Make minimal, targeted edits. Do not refactor unrelated code while fixing something else. Run ruff (check and format), mypy and the tests before committing.
