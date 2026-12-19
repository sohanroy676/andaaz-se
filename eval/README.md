# Evaluation

Two proofs for judges (design section 9). Run them from `backend/` on a real, consented video after it has been processed (`uv run python -m andaaz.cli run ...`).

## 1. Baseline vs Andaaz Se
The same transcript (and the video if under 20 MB) goes through one prompt: "write the recipe". That is what existing video-to-recipe tools do.

```bash
MODEL=gemini uv run python -m andaaz.cli baseline <recipe_id>
```
Writes `eval/results/baseline-<recipe_id>.md`: a table with the baseline's amount next to our range, provenance and timestamp for every ingredient.

## 2. Mini-eval numbers
After showing the recipe to the cook, copy `labels/example.yaml` to `labels/<recipe_id>.yaml` and mark each quantity (`confirmed`, `wrong`, `unsure`) and each "until" step's done frame (`correct`, `wrong`, `unsure`). Then:

```bash
uv run python -m andaaz.cli score <recipe_id> --labels ../eval/labels/<recipe_id>.yaml
```
Writes `eval/results/score-<recipe_id>.md` with: % of quantities the cook confirmed, % of done-frames judged correct, and the number of Ask Dadi questions. Report these numbers in `WRITEUP.md` exactly as measured, even when modest.

Do not commit transcripts or frames of real people; the result tables contain only ingredient names, amounts and timestamps.
