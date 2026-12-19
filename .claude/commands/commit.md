---
description: Review, self-check and commit current changes (Conventional Commits)
allowed-tools: Bash(git status:*), Bash(git diff:*), Bash(git add:*), Bash(git commit:*), Bash(git log:*), Bash(uv run pytest:*), Bash(uv run ruff:*), Bash(uv run mypy:*)
---

# /commit

1. Run `git status` and `git diff`. Confirm no `.env`, media or `samples/` files are staged.
2. Run the backend tests, `ruff check`, `ruff format` and `mypy` (and frontend lint if it changed); fix everything.
3. Self-review per `.claude/rules/code-quality-review.md`.
4. Stage the relevant files and commit per `.claude/rules/commit-style.md`. Do not push without being asked.
