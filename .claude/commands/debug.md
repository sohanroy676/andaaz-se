---
description: Fix a bug: reproduce, find root cause, minimal fix, regression test
argument-hint: <bug description>
---

# /debug $ARGUMENTS

1. Reproduce first. For a wrong recipe, rerun the failing stage from its saved intermediate output (transcript, utterance labels, timeline, evidence windows) instead of rerunning everything; this also saves free-tier model calls.
2. Find the stage where the output first goes wrong. State the root cause in one or two sentences before changing code.
3. Make the minimal fix; do not refactor unrelated code.
4. Add a regression test using a small fixture (`.claude/rules/testing.md`), then run the full suite.
5. Self-review (`.claude/rules/code-quality-review.md`) and commit with `fix(scope):`, naming the root cause in the body.
6. Note the fix in `memory-bank/progress.md`.
