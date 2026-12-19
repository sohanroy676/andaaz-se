# ADR-0002: Choose evidence frames by cue type, not by a fixed window

## Status
Accepted

## Date
2026-12-19

## Context
A cook says "jab tak" and the target ("golden brown") is spoken a few seconds later or never, and the state is only visible minutes later at the end of the step. Gestures such as "itna" usually lag the word. A fixed window of a few seconds around the trigger word grabs the wrong frames in all these cases.

## Decision
Split the transcript into utterances, label each with a cue type and target state, build a step timeline, and pick frames per cue type. Quantity and action cues use a window from 3 s before to 6 s after the utterance. Until-cues are searched from the utterance to the end of the step, with extra frames just before the next action, and stay open until a linked confirmation, the next action on the same vessel, or a recording cut closes them. A cut makes the step's time "unknown, go by look".

## Alternatives considered
- Fixed window around the word: simple, but fails the delayed-cue case.
- One whole-video model call: hides the evidence and hallucinates quantities. Kept only as a cross-check of step boundaries.

## Consequences
More code (`utterances`, `timeline`, `windows`) before vision can work, and the step timeline becomes the part every later stage depends on. Evidence is explainable: each quantity points to the frames and timestamps that support it.
