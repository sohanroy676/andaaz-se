# ADR-0003: Gemini free tier by default, Nova in Private mode

## Status
Accepted

## Date
2026-12-19

## Context
Everything must be free. Gemini Flash has a free tier that takes video and images, but on that tier Google may use the data to improve its products. The videos show family members. Bedrock Nova 2 Lite takes images and video but not audio, and costs credits, not zero.

## Decision
Default to Gemini Flash for vision and reasoning, with a consent notice at upload. A Private mode toggle routes all model calls to Nova 2 Lite and sends nothing to Gemini. Speech always goes through Amazon Transcribe. All calls go through `andaaz/models.py` so the provider is one config value.

## Alternatives considered
- Nova only: simplest privacy story, but it spends credits and weaker Indian-food quality is likely.
- Gemini only: no fallback if the free-tier rate limit is hit during the demo.

## Consequences
Two providers to keep prompt-compatible, and a privacy test that Private mode never reaches Gemini. The vision call budget (12 per video) and retry-then-fallback logic protect the demo from rate limits.
