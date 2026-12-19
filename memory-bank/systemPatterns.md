# System Patterns

## Naming
- Package `andaaz`; modules and functions snake_case, classes PascalCase. One module per pipeline stage in `pipeline/`.
- Cue types are the enum `CueType`: QUANTITY, ACTION, UNTIL_STATE, DURATION, SENSORY, TIP, CONFIRM, QUESTION, CHATTER. Provenance values: `said`, `seen`, `inferred`, `user`.

## Patterns
- Each stage is a pure function from the previous stage's saved output to its own, persisted under `work/` so it can be rerun alone and tested from fixtures.
- Pydantic models are the contract between stages and for the API. Model replies must parse into them; one repair retry, then surface an error or a question.
- Amount precedence when sources disagree: user answer, then clear vision (confidence 0.7 or more), then a stated amount, then lexicon range, then LLM guess. A gap larger than 2x becomes a question.
- Ranking questions: at most 6, ordered by impact on the dish (sugar and ghee before garnish).
- Text handling is script-agnostic: Hindi arrives in Devanagari, English in Roman, and the lexicon lists both.

## Avoid
- Fixed frame windows around a trigger word.
- LLM calls inside deterministic stages, or calling a provider outside `models.py`.
- Single-number quantities without evidence.
- Committing media, `.env` or anything under `samples/`.
- Polishing one stage before the whole chain runs end to end.
