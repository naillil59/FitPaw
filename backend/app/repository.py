"""Persistence.

- SupabaseRepository: reads `Fitness`, writes `Workout` + per-day tables via PostgREST.
- DevRepository: no Supabase needed; sample profile for local testing.
- Both keep the FULL plan as JSON on disk, because the per-day tables can only hold
  one (reps, sets, rest) summary per day, not the exercise list.
"""
import json
import uuid
from pathlib import Path
from typing import Any, Protocol

import httpx
from fastapi import HTTPException

from .config import settings
from .mapping import catalog_row, exercise_category, summarize_day

DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


class Repository(Protocol):
    def get_profile(self, user_id: str) -> dict[str, Any] | None: ...
    def save_plan(self, user_id: str, profile: dict[str, Any], plan: dict[str, Any]) -> str: ...
    def get_plan(self, user_id: str) -> dict[str, Any] | None: ...


class _FilePlans:
    def _path(self, user_id: str) -> Path:
        safe = "".join(c for c in user_id if c.isalnum() or c == "-")
        return settings.data_dir / f"{safe}.json"

    def write_plan(self, user_id: str, plan: dict[str, Any]) -> None:
        path = self._path(user_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(plan, indent=2))

    def get_plan(self, user_id: str) -> dict[str, Any] | None:
        path = self._path(user_id)
        return json.loads(path.read_text()) if path.exists() else None


class DevRepository(_FilePlans):
    SAMPLE = {
        "Goals": "build_muscle", "Activity Level": 3,
        "equipment": "machines", "workouts_per_week": 3,
    }

    def get_profile(self, user_id: str) -> dict[str, Any] | None:
        return dict(self.SAMPLE, id=user_id, workout_id=str(uuid.uuid5(uuid.NAMESPACE_DNS, user_id)))

    def save_plan(self, user_id: str, profile: dict[str, Any], plan: dict[str, Any]) -> str:
        plan_id = profile["workout_id"]
        self.write_plan(user_id, {**plan, "plan_id": plan_id})
        return plan_id


class SupabaseRepository(_FilePlans):
    def __init__(self) -> None:
        self.base = f"{settings.supabase_url}/rest/v1"
        self.headers = {
            "apikey": settings.supabase_key,
            "Authorization": f"Bearer {settings.supabase_key}",
            "Content-Type": "application/json",
        }

    def _call(self, method: str, table: str, params: dict | None = None, body: Any = None) -> list[dict]:
        try:
            resp = httpx.request(
                method, f"{self.base}/{table}", params=params, json=body,
                headers={**self.headers, "Prefer": "return=representation"}, timeout=15,
            )
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail="Could not reach Supabase.") from exc
        if resp.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"Supabase {table} error: {resp.text[:200]}")
        return resp.json() if resp.content else []

    def get_profile(self, user_id: str) -> dict[str, Any] | None:
        rows = self._call("GET", "Fitness", {"id": f"eq.{user_id}", "select": "*"})
        return rows[0] if rows else None

    @staticmethod
    def _day_key(day: str) -> tuple[str, str]:
        # Monday's table links via `id`; the other day tables link via `wout_id`.
        return ("id", "Monday") if day == "monday" else ("wout_id", day.capitalize())

    def _catalog_ids(self, exercises: list[dict[str, Any]]) -> dict[tuple[str, str], str]:
        """Find or create Upper/Lower/Core/Cardio rows by name. Returns {(table, name): id}."""
        by_table: dict[str, dict[str, dict[str, Any]]] = {}
        for ex in exercises:
            by_table.setdefault(exercise_category(ex.get("muscle_group")), {})[ex["name"]] = ex
        ids: dict[tuple[str, str], str] = {}
        for table, named in by_table.items():
            quoted = ",".join('"' + n.replace("\\", "\\\\").replace('"', '\\"') + '"' for n in named)
            for row in self._call("GET", table, {"select": "id,name", "name": f"in.({quoted})"}):
                ids[(table, row["name"])] = row["id"]
            missing = [catalog_row(ex) for n, ex in named.items() if (table, n) not in ids]
            if missing:
                for row in self._call("POST", table, body=missing):
                    ids[(table, row["name"])] = row["id"]
        return ids

    def save_plan(self, user_id: str, profile: dict[str, Any], plan: dict[str, Any]) -> str:
        wid = profile.get("workout_id")
        if not wid:
            raise HTTPException(status_code=409, detail="Fitness row has no workout_id.")
        name = f"{plan.get('split', 'plan')} week of {plan.get('week_start')}"
        new_ids = {d: str(uuid.uuid4()) for d in DAYS}

        # Resolve catalog rows first so a failure here leaves the old plan untouched.
        all_ex = [e for day in plan["days"] for e in day.get("exercises", [])]
        catalog = self._catalog_ids(all_ex)

        existing = self._call("GET", "Workout", {"wout_id": f"eq.{wid}", "select": "*"})
        if existing:  # overwrite: exercises, then day rows (FKs), then repoint Workout
            self._call("DELETE", "Exercises", {"plan_id": f"eq.{wid}"})
            for d in DAYS:
                col, table = self._day_key(d)
                self._call("DELETE", table, {col: f"eq.{existing[0][d]}"})
            self._call("PATCH", "Workout", {"wout_id": f"eq.{wid}"}, {**new_ids, "plan_name": name})
        else:
            self._call("POST", "Workout", body={"wout_id": wid, **new_ids, "plan_name": name})

        links: list[dict[str, Any]] = []
        for d, day in zip(DAYS, plan["days"]):
            col, table = self._day_key(d)
            self._call("POST", table, body={col: new_ids[d], **summarize_day(day)})
            for pos, ex in enumerate(day.get("exercises", [])):
                cat = exercise_category(ex.get("muscle_group"))
                links.append({
                    "plan_id": wid, "day": d, "day_wout_id": new_ids[d], "position": pos,
                    "sets": ex.get("sets"), "reps": ex.get("reps"),
                    **{f"{c.lower()}_id": (catalog[(cat, ex["name"])] if c == cat else None)
                       for c in ("Upper", "Lower", "Core", "Cardio")},
                })
        if links:
            self._call("POST", "Exercises", body=links)

        self.write_plan(user_id, {**plan, "plan_id": wid})
        return wid


def get_repository() -> Repository:
    return SupabaseRepository() if settings.supabase_url else DevRepository()
