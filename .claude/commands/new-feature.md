---
description: Implement a feature on a branch with tests, review and commit
argument-hint: <feature description>
---

# /new-feature $ARGUMENTS

1. Restate acceptance criteria (input, output, edge cases, what "done" looks like). If vague, ask for the missing detail first.
2. Check `memory-bank/architecture.md`, `docs/design.md` and `ROADMAP.md` so the feature matches the plan and the current version target. If it is not in the roadmap, say so and ask whether it displaces something on the cut list.
3. Create a branch per `.claude/rules/git-workflow.md`.
4. Implement with minimal, targeted changes.
5. Write or update tests per `.claude/rules/testing.md`; run the full suite.
6. Run ruff, mypy (backend) or lint (frontend); fix all warnings.
7. Self-review per `.claude/rules/code-quality-review.md`.
8. Commit per `.claude/rules/commit-style.md`.
9. Update `memory-bank/progress.md`, `activeContext.md` and the status in `ROADMAP.md`.
10. Summarize the change in plain English and say whether it is ready to merge.
