"""Map a `Fitness` table row to the ML service's request contract, and
summarize an ML day for the per-weekday DB tables."""
import re
from typing import Any

from .config import settings

KNOWN_GOALS = {
    "build_muscle", "muscle_gain", "gain_muscle", "build_strength", "strength",
    "lose_fat", "lose_weight", "weight_loss", "body_recomposition", "recomposition",
    "tone_up", "toning", "improve_endurance", "endurance", "general_fitness",
    "maintain", "maintenance",
}
# Fitness.equipment CHECK values -> ML equipment values
EQUIPMENT_MAP = {"none": "bodyweight", "free_weights": "dumbbells", "machines": "full_gym"}


# Values the onboarding screen writes (user-goals.tsx) that the ML does not know by name.
GOAL_ALIASES = {"stay_healthy": "general_fitness", "get_stronger": "build_strength"}


def _goal(raw: Any) -> str:
    """Goals is a comma-separated list; use the first one the ML understands."""
    for part in re.split(r"[,;]", str(raw or "")):
        slug = re.sub(r"[^a-z0-9]+", "_", part.strip().lower()).strip("_")
        slug = GOAL_ALIASES.get(slug, slug)
        if slug in KNOWN_GOALS:
            return slug
    return "general_fitness"


def _experience(activity_level: Any) -> str:
    # Fitness has no experience column; derive a safe estimate from "Activity Level".
    try:
        level = int(activity_level)
    except (TypeError, ValueError):
        return "beginner"
    return "beginner" if level <= 2 else "intermediate" if level == 3 else "advanced"


def fitness_row_to_ml_request(row: dict[str, Any], week_start: str | None = None) -> dict[str, Any]:
    days = row.get("workouts_per_week") or 3
    req = {
        "goal": _goal(row.get("Goals")),
        "experience": _experience(row.get("Activity Level")),
        "days_per_week": max(1, min(6, int(days))),  # DB allows 7, ML allows 1-6
        "session_minutes": settings.default_session_minutes,
        "equipment": EQUIPMENT_MAP.get(row.get("equipment") or "none", "bodyweight"),
    }
    if week_start:
        req["week_start"] = week_start
    return req


def _leading_int(text: Any) -> int:
    m = re.match(r"\s*(\d+)", str(text))
    return int(m.group(1)) if m else 0


def summarize_day(day: dict[str, Any]) -> dict[str, Any]:
    """Collapse a day to the single (reps, sets, rest) row the day tables allow."""
    exercises = day.get("exercises") or []
    if day.get("type") == "rest" or not exercises:
        return {"reps": 0, "sets": 0, "rest": True}
    return {
        "reps": _leading_int(exercises[0].get("reps")),
        "sets": sum(int(e.get("sets") or 0) for e in exercises),
        "rest": False,
    }


UPPER = {"chest", "back", "shoulders", "biceps", "triceps"}
LOWER = {"legs", "glutes_hamstrings", "calves", "glutes", "quads", "hamstrings"}
CORE = {"core"}


def exercise_category(muscle_group: Any) -> str:
    """Which catalog table an ML exercise belongs to: Upper, Lower, Core or Cardio."""
    mg = str(muscle_group or "").lower()
    if mg in UPPER:
        return "Upper"
    if mg in LOWER:
        return "Lower"
    if mg in CORE:
        return "Core"
    return "Cardio"  # cardio, mobility and anything unrecognised


def catalog_row(ex: dict[str, Any]) -> dict[str, Any]:
    """Row for Upper/Lower/Core/Cardio (name and description are NOT NULL)."""
    mg = ex.get("muscle_group") or "general"
    return {
        "name": ex["name"],
        "description": f"{ex['name']} - targets {str(mg).replace('_', ' ')}.",
        "musc_wked": str(mg),
        "equipment": ", ".join(ex.get("equipment") or []) or "bodyweight",
    }
