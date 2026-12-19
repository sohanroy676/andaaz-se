# CLAUDE.md

@AGENTS.md

## Session context
@memory-bank/projectBrief.md
@memory-bank/activeContext.md
@memory-bank/progress.md

Read on demand: `memory-bank/architecture.md` (folders, pipeline), `memory-bank/tech-stack.md` (commands, env, free-tier limits), `memory-bank/systemPatterns.md`, `docs/design.md` (full design), `docs/research.md`, `ROADMAP.md`, `docs/adr/`.

## Status
Feature complete in code (0.1.0 to 0.3.0 built, 2026-12-19): backend pipeline, API, CLI, web app, eval tooling, all offline by default (ADR 0005). Remaining work needs the user's machine: AWS account, keys, consented videos, real-run mini-eval, Amplify deploy, demo video. See `memory-bank/activeContext.md`.

## Workflow
Rules in `.claude/rules/` load automatically (security, git workflow, commit style, testing, self-review, session efficiency). Slash commands: `/new-feature`, `/debug`, `/commit`. At the end of a session update `memory-bank/progress.md` and `activeContext.md`.

## Background tasks
Never sleep-and-poll. Start long jobs (a pipeline run on a video, a deploy, CI) with `run_in_background` and act on the completion event. Use output filters that match failure as well as success, for example `grep -E --line-buffered "Traceback|Error|FAILED|passed|done"`.
