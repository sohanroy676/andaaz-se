"""Command line: run one video through the pipeline, run the synthetic demo, answer questions.

uv run python -m andaaz.cli run samples/halwa.mp4 --dish "Gajar ka halwa"
uv run python -m andaaz.cli demo
uv run python -m andaaz.cli answer <recipe_id> qty-ghee right
"""

from __future__ import annotations

import argparse
import io
import logging
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

from andaaz.db import make_store
from andaaz.demo import make_demo_video, write_demo_transcript
from andaaz.pipeline.runner import Pipeline, PipelineError, raw_key
from andaaz.pipeline.validate import fmt_ts, pending_questions
from andaaz.schemas import Answer, Job, JobMeta, Recipe
from andaaz.settings import Settings, get_settings
from andaaz.storage import make_storage


def new_job_id() -> str:
    return uuid.uuid4().hex[:12]


def create_local_job(pipeline: Pipeline, video: Path, meta: JobMeta) -> Job:
    job_id = new_job_id()
    key = raw_key(job_id, video.name)
    pipeline.storage.upload_file(key, video, meta.content_type)
    job = Job(
        job_id=job_id,
        created=datetime.now(UTC).isoformat(),
        video_key=key,
        private_mode=meta.private_mode,
        meta=meta,
    )
    pipeline.store.put_job(job)
    return job


def summary(recipe: Recipe) -> str:
    lines = [
        f"# {recipe.title}  (model: {recipe.model}, private: {recipe.private_mode})",
        "",
        "Ingredients:",
    ]
    for i in recipe.ingredients:
        q = i.qty
        amount = f"{q.min:g}" if q.min == q.max else f"{q.min:g}-{q.max:g}"
        lines.append(
            f"  - {i.name}: {amount} {q.unit} [{i.provenance.value}, conf {i.confidence:.2f}] "
            f'@ {", ".join(fmt_ts(t) for t in i.evidence_ts[:3])}  "{i.said or ""}"'
        )
    if recipe.prerequisites:
        lines += ["", "Before you start:"] + [f"  - {p.text}" for p in recipe.prerequisites]
    lines += ["", "Steps:"]
    for s in recipe.steps:
        mins = (
            "time unknown, go by look"
            if s.time_unknown
            else (f"{s.minutes.min:g}-{s.minutes.max:g} min" if s.minutes else "")
        )
        done = f" done@{fmt_ts(s.done_ts)}" if s.done_ts is not None else ""
        lines.append(
            f"  {s.n}. [{s.track}] {s.text}  ({fmt_ts(s.start)}-{fmt_ts(s.end)}{done}) {mins}"
        )
        if s.look_for:
            lines.append(f"       look for: {'; '.join(s.look_for)}")
    pending = pending_questions(recipe)
    if pending:
        lines += ["", f"Ask Dadi ({len(pending)}):"] + [f"  - [{q.id}] {q.text}" for q in pending]
    if recipe.warnings:
        lines += ["", "Warnings:"] + [f"  - {w}" for w in recipe.warnings]
    if recipe.safety:
        lines += ["", "Safety:"] + [f"  - {w}" for w in recipe.safety]
    return "\n".join(lines)


def _pipeline(settings: Settings) -> Pipeline:
    return Pipeline(settings, make_storage(settings), make_store(settings))


def cmd_run(args: argparse.Namespace, settings: Settings) -> int:
    video = Path(args.video)
    if not video.is_file():
        print(f"No such file: {video}", file=sys.stderr)
        return 2
    pipeline = _pipeline(settings)
    meta = JobMeta(
        cook=args.cook,
        dish=args.dish,
        servings=args.servings,
        katori_ml=args.katori_ml,
        private_mode=args.private,
        consent=True,
        filename=video.name,
    )
    job = create_local_job(pipeline, video, meta)
    try:
        recipe = pipeline.run(
            job.job_id, fixture=Path(args.transcript) if args.transcript else None
        )
    except PipelineError as exc:
        print(f"Failed at {exc.stage.value}: {exc}", file=sys.stderr)
        return 1
    print(summary(recipe))
    print(f"\nRecipe id: {recipe.id}")
    return 0


def cmd_demo(args: argparse.Namespace, settings: Settings) -> int:
    out = Path(args.out)
    video = make_demo_video(out / "demo.mp4")
    transcript = write_demo_transcript(out / "demo.transcript.json")
    if args.files_only:
        print(f"Wrote {video} and {transcript}")
        return 0
    ns = argparse.Namespace(
        video=str(video),
        transcript=str(transcript),
        cook="Dadi (demo)",
        dish="Gajar ka halwa",
        servings=4,
        katori_ml=None,
        private=args.private,
    )
    return cmd_run(ns, settings)


def cmd_answer(args: argparse.Namespace, settings: Settings) -> int:
    pipeline = _pipeline(settings)
    answer = Answer(question_id=args.question_id, choice=args.choice, text=args.text)
    recipe = pipeline.answer(args.recipe_id, [answer])
    print(summary(recipe))
    return 0


def cmd_baseline(args: argparse.Namespace, settings: Settings) -> int:
    from andaaz import evaluation
    from andaaz.models import get_model
    from andaaz.schemas import Stage, Transcript

    pipeline = _pipeline(settings)
    recipe = pipeline.store.get_recipe(args.recipe_id)
    tx = pipeline._load(args.recipe_id, Stage.TRANSCRIBE, Transcript)
    if recipe is None or tx is None:
        print("No such recipe or transcript", file=sys.stderr)
        return 2
    video = pipeline.workdir(args.recipe_id) / "video.mp4"
    base = evaluation.run_baseline(tx, get_model(settings, private_mode=recipe.private_mode), video)
    report = evaluation.compare(recipe, base)
    _write(args.out, f"baseline-{recipe.id}.md", report)
    return 0


def cmd_score(args: argparse.Namespace, settings: Settings) -> int:
    from andaaz import evaluation

    recipe = _pipeline(settings).store.get_recipe(args.recipe_id)
    if recipe is None:
        print("No such recipe", file=sys.stderr)
        return 2
    report = evaluation.score_report(recipe, evaluation.load_labels(Path(args.labels)))
    _write(args.out, f"score-{recipe.id}.md", report)
    return 0


def _write(out: str, name: str, text: str) -> None:
    print(text)
    path = Path(out) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n", "utf-8")
    print(f"\nWrote {path}")


def main(argv: list[str] | None = None) -> int:
    # A piped Windows console defaults to cp1252, which cannot print Hindi.
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    parser = argparse.ArgumentParser(prog="andaaz")
    sub = parser.add_subparsers(dest="cmd", required=True)

    run = sub.add_parser("run", help="Run one video through the pipeline")
    run.add_argument("video")
    run.add_argument(
        "--transcript", help="Transcript JSON (Transcribe format) instead of calling Transcribe"
    )
    run.add_argument("--cook")
    run.add_argument("--dish")
    run.add_argument("--servings", type=int)
    run.add_argument("--katori-ml", type=float)
    run.add_argument("--private", action="store_true", help="Private mode: Nova only, never Gemini")

    demo = sub.add_parser("demo", help="Generate the synthetic demo video and run it")
    demo.add_argument("--out", default="var/demo")
    demo.add_argument("--files-only", action="store_true")
    demo.add_argument("--private", action="store_true")

    ans = sub.add_parser("answer", help="Answer an Ask Dadi question")
    ans.add_argument("recipe_id")
    ans.add_argument("question_id")
    ans.add_argument("choice", choices=["less", "right", "more", "dont_know", "value"])
    ans.add_argument("--text")

    bl = sub.add_parser("baseline", help="One-shot LLM baseline vs Andaaz Se for a recipe")
    bl.add_argument("recipe_id")
    bl.add_argument("--out", default="../eval/results")

    sc = sub.add_parser("score", help="Mini-eval numbers from a labels file")
    sc.add_argument("recipe_id")
    sc.add_argument("--labels", required=True)
    sc.add_argument("--out", default="../eval/results")

    args = parser.parse_args(argv)
    settings = get_settings()
    handlers = {
        "run": cmd_run,
        "demo": cmd_demo,
        "answer": cmd_answer,
        "baseline": cmd_baseline,
        "score": cmd_score,
    }
    return handlers[args.cmd](args, settings)


if __name__ == "__main__":
    raise SystemExit(main())
