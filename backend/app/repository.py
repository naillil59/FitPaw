"""Persistence: reads `Fitness`; writes `Workout`, the day tables, `Exercises` and the
Upper/Lower/Core/Cardio catalog through Supabase's REST API (service key, server only)."""
import re
import uuid
from datetime import date, timedelta
from typing import Any, Protocol

import httpx
from fastapi import HTTPException

from .config import settings
from .mapping import catalog_row, exercise_category, summarize_day

DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
CATEGORIES = ("Upper", "Lower", "Core", "Cardio")
MINUTES_PER_SET = 3  # estimated_minutes is not stored; the generator budgets about 3 min per set


class Repository(Protocol):
    def get_profile(self, user_id: str) -> dict[str, Any] | None: ...
    def save_plan(self, user_id: str, profile: dict[str, Any], plan: dict[str, Any]) -> str: ...
    def get_plan(self, user_id: str) -> dict[str, Any] | None: ...


class SupabaseRepository:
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

        return wid


    def get_plan(self, user_id: str) -> dict[str, Any] | None:
        profile = self.get_profile(user_id)
        wid = profile.get("workout_id") if profile else None
        workouts = self._call("GET", "Workout", {"wout_id": f"eq.{wid}", "select": "*"}) if wid else []
        if not workouts:
            return None
        workout = workouts[0]
        rows = self._call("GET", "Exercises", {
            "plan_id": f"eq.{wid}", "order": "position",
            "select": "day,position,sets,reps," + ",".join(f"{c}(*)" for c in CATEGORIES),
        })
        split, _, week_start = (workout.get("plan_name") or "").partition(" week of ")
        try:
            monday = date.fromisoformat(week_start)
        except ValueError:
            monday = None
        days = []
        for i, d in enumerate(DAYS):
            col, table = self._day_key(d)
            day_row = self._call("GET", table, {col: f"eq.{workout[d]}", "select": "rest"})
            exercises = []
            for r in (r for r in rows if r["day"] == d):
                cat = next((r[c] for c in CATEGORIES if r.get(c)), {})
                name = cat.get("name") or ""
                sets = r["sets"] or 0
                exercises.append({
                    "exercise_id": re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_"),
                    "name": name, "muscle_group": cat.get("musc_wked"),
                    "equipment": [e.strip() for e in (cat.get("equipment") or "").split(",") if e.strip()],
                    "sets": r["sets"], "reps": r["reps"],
                    "estimated_minutes": sets * MINUTES_PER_SET,  # not stored; approximation
                })
            days.append({
                "date": (monday + timedelta(days=i)).isoformat() if monday else None,
                "day": d.capitalize(),
                "type": "workout" if exercises else "rest",
                "focus": (split or "full_body") if exercises else "rest",
                "estimated_minutes": sum(e["estimated_minutes"] for e in exercises),
                "exercises": exercises,
            })
        return {
            "plan_id": wid, "week_start": monday.isoformat() if monday else None,
            "plan_length_days": 7, "split": split or None, "days": days,
        }


def get_repository() -> Repository:
    if not settings.supabase_url or not settings.supabase_key:
        raise HTTPException(status_code=500, detail="Supabase is not configured on the server.")
    return SupabaseRepository()
