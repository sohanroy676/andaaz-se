"""Job and recipe records: DynamoDB tables, or JSON files for offline runs."""

from __future__ import annotations

import json
import threading
import time
from abc import ABC, abstractmethod
from decimal import Decimal
from pathlib import Path
from typing import Any

from andaaz.schemas import Job, Recipe
from andaaz.settings import Settings
from andaaz.storage import check_key


class Store(ABC):
    @abstractmethod
    def put_job(self, job: Job) -> None: ...

    @abstractmethod
    def get_job(self, job_id: str) -> Job | None: ...

    @abstractmethod
    def put_recipe(self, recipe: Recipe) -> None: ...

    @abstractmethod
    def get_recipe(self, recipe_id: str) -> Recipe | None: ...

    @abstractmethod
    def list_recipes(self) -> list[Recipe]: ...

    @abstractmethod
    def delete(self, job_id: str, recipe_id: str | None) -> None: ...


class LocalStore(Store):
    def __init__(self, root: Path) -> None:
        self.root = root
        self.lock = threading.Lock()
        for sub in ("jobs", "recipes"):
            (root / sub).mkdir(parents=True, exist_ok=True)

    def _file(self, kind: str, ident: str) -> Path:
        return self.root / kind / f"{check_key(ident)}.json"

    def _write(self, path: Path, text: str) -> None:
        with self.lock:
            tmp = path.with_suffix(".tmp")
            tmp.write_text(text, encoding="utf-8")
            # Windows refuses to replace a file that is open, for example by a virus scanner
            # or a second process, so try again for a moment.
            for attempt in range(20):
                try:
                    tmp.replace(path)
                    return
                except PermissionError:
                    if attempt == 19:
                        raise
                    time.sleep(0.05)

    def _read(self, path: Path) -> str | None:
        # Same lock as writing: the web app polls a job while the pipeline updates it.
        with self.lock:
            return path.read_text("utf-8") if path.is_file() else None

    def put_job(self, job: Job) -> None:
        self._write(self._file("jobs", job.job_id), job.model_dump_json())

    def get_job(self, job_id: str) -> Job | None:
        text = self._read(self._file("jobs", job_id))
        return Job.model_validate_json(text) if text is not None else None

    def put_recipe(self, recipe: Recipe) -> None:
        self._write(self._file("recipes", recipe.id), recipe.model_dump_json())

    def get_recipe(self, recipe_id: str) -> Recipe | None:
        text = self._read(self._file("recipes", recipe_id))
        return Recipe.model_validate_json(text) if text is not None else None

    def list_recipes(self) -> list[Recipe]:
        files = sorted((self.root / "recipes").glob("*.json"), key=lambda p: p.stat().st_mtime)
        texts = [self._read(p) for p in reversed(files)]
        return [Recipe.model_validate_json(t) for t in texts if t is not None]

    def delete(self, job_id: str, recipe_id: str | None) -> None:
        self._file("jobs", job_id).unlink(missing_ok=True)
        if recipe_id:
            self._file("recipes", recipe_id).unlink(missing_ok=True)


def _to_ddb(data: dict[str, Any]) -> dict[str, Any]:
    # DynamoDB wants Decimal, not float.
    converted: dict[str, Any] = json.loads(json.dumps(data), parse_float=Decimal)
    return converted


def _from_ddb(item: dict[str, Any]) -> dict[str, Any]:
    def plain(v: Any) -> Any:
        if isinstance(v, Decimal):
            return int(v) if v == v.to_integral_value() else float(v)
        if isinstance(v, dict):
            return {k: plain(x) for k, x in v.items()}
        if isinstance(v, list):
            return [plain(x) for x in v]
        return v

    result: dict[str, Any] = plain(item)
    return result


class DynamoStore(Store):
    """Jobs table keyed by `job_id`, Recipes table keyed by `id` (the recipe JSON is stored
    as attributes so it is readable in the console for the demo)."""

    def __init__(self, settings: Settings, resource: Any = None) -> None:
        import boto3

        ddb = resource or boto3.resource("dynamodb", region_name=settings.aws_region)
        self.jobs = ddb.Table(settings.ddb_jobs_table)
        self.recipes = ddb.Table(settings.ddb_recipes_table)

    def put_job(self, job: Job) -> None:
        self.jobs.put_item(Item=_to_ddb(job.model_dump(mode="json")))

    def get_job(self, job_id: str) -> Job | None:
        item = self.jobs.get_item(Key={"job_id": job_id}).get("Item")
        return Job.model_validate(_from_ddb(item)) if item else None

    def put_recipe(self, recipe: Recipe) -> None:
        data = recipe.model_dump(mode="json")
        # Step-level per_step dicts have int keys; JSON turns them into strings already.
        self.recipes.put_item(Item=_to_ddb(data))

    def get_recipe(self, recipe_id: str) -> Recipe | None:
        item = self.recipes.get_item(Key={"id": recipe_id}).get("Item")
        return Recipe.model_validate(_from_ddb(item)) if item else None

    def list_recipes(self) -> list[Recipe]:
        items = self.recipes.scan(Limit=50).get("Items", [])
        return [Recipe.model_validate(_from_ddb(i)) for i in items]

    def delete(self, job_id: str, recipe_id: str | None) -> None:
        self.jobs.delete_item(Key={"job_id": job_id})
        if recipe_id:
            self.recipes.delete_item(Key={"id": recipe_id})


def make_store(settings: Settings) -> Store:
    if settings.db == "dynamodb":
        return DynamoStore(settings)
    return LocalStore(settings.var_dir / "db")
