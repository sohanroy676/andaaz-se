# Testing

- Tests never call Gemini, Bedrock, Transcribe or S3. Stub them at `andaaz/models.py` and the AWS client boundary, using small recorded fixtures in `backend/tests/fixtures/` (short transcripts, a few frames).
- Deterministic stages get real tests, written to break them: `utterances` splitting and unfinished-clause merging, `timeline` step boundaries and open "until" conditions, `windows` per cue type, `validate` rules, units lexicon ranges. Include Devanagari, Roman and mixed-script transcripts, a recording cut, and a video that ends mid-"jab tak".
- The delayed-cue case is a required regression test: "jab tak" said at t, "golden brown" visible minutes later; the window must reach the end of the step.
- Privacy test: with `private_mode=true` the Gemini client is never called.
- Layout: `backend/tests/unit/test_<module>.py`, `backend/tests/pipeline/test_<scenario>.py` for fixture-driven runs. Frontend: component tests for the Ask Dadi and recipe card screens.
- Run the full suite (`uv run pytest`) before committing. Fix failing tests at the root cause; never delete or skip one to get green.
- Report the accuracy mini-eval numbers (`eval/`) as measured, even when modest.
