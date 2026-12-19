# ADR-0004: Amounts are resolved deterministically; the recipe agent writes wording only

## Status
Accepted

## Date
2026-12-19

## Context
The hard rule is that every quantity carries a range, a provenance, an evidence timestamp and a confidence, and that sources are ranked (Dadi's answer > clear vision >= 0.7 > a stated amount > the lexicon > a guess). If the LLM writes the whole `Recipe`, it can silently replace a range with a single number or drop the evidence, and structured output only guarantees the JSON shape, not that rule.

## Decision
`pipeline/agent.py` has two parts. `assemble()` is deterministic: it builds every ingredient amount, step time and evidence timestamp from the labels, the timeline, the vision observations and the units lexicon, applying the precedence and the 2x disagreement rule. `write_text()` then calls a Strands agent (tools: `units_lexicon`, `get_transcript`, `get_frames`) that returns `RecipeText`: title, step text in English and Hindi, look-for cues. Step text that states a number with a unit is rejected.

## Alternatives considered
- Agent writes the full `Recipe` and the validator fixes it: needs many repair rounds and cannot recover lost evidence.
- No LLM wording: works offline (and is the fallback), but template text reads poorly.

## Consequences
The recipe is reproducible and testable without a model, and the offline demo runs with no keys. The LLM cannot improve an amount; only vision, a stated amount or Dadi can. Ask Dadi answers apply instantly without a model call.
