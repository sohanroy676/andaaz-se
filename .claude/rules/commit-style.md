# Commit Style

After tests pass (see `testing.md`):

1. Review `git status` and `git diff`. Stage only the relevant files.
2. Message format: `type(scope): short summary` in imperative mood, under 50 characters. Types: feat, fix, refactor, chore, docs, test, perf, style.
3. Scopes follow the pipeline: `ingest`, `transcribe`, `utterances`, `timeline`, `windows`, `vision`, `agent`, `validate`, `clips`, `api`, `web`, `infra`, `docs`.
4. Add a 1 to 3 line body explaining why, not what.
   Example: `fix(windows): search until-cues to end of step`
5. Never commit `.env`, media or anything under `samples/` or `var/`.
