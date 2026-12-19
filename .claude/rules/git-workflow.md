# Git Workflow

- Work on a short-lived branch per task: `feat/<name>`, `fix/<name>`, `chore/<name>`, `docs/<name>`. Do not use auto-generated names such as `claude/...`.
- Branch from an up-to-date `main`. Several people (and AI tools) edit this repo, so pull before starting and merge small and often.
- `main` must always pass CI and run. Merge into `main` only after tests pass, with a plain summary of what changed and why. Use a PR when someone else should look; a fast-forward merge is fine for small solo changes.
- Never force-push, rewrite shared history or delete branches or tags without explicit confirmation.
- Commit history must start after the hackathon opened (17 Dec 2026). Never import old project history or squash in outside work.
- After a push, watch CI to completion and report every terminal state; do not report green unseen.
