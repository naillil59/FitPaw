"""FitPaw Phase 1: deterministic, rule-based seven-day workout generator.

No third-party dependencies. This is a baseline recommender, NOT a trained ML model.
Integrate using generate_workout(profile) -> JSON-serializable dict.
"""
from __future__ import annotations

import csv
from collections import Counter
from datetime import date, timedelta
from itertools import combinations
from pathlib import Path
from typing import Any, Dict, List, Mapping

EXERCISE_PATH = Path(__file__).with_name("exercises.csv")
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
DAY_LOOKUP = {name.lower(): i for i, name in enumerate(WEEKDAYS)}
DEFAULT_DAYS = {
    1: (0,),
    2: (0, 3),
    3: (0, 2, 4),
    4: (0, 1, 3, 4),
    5: (0, 1, 2, 4, 5),
    6: (0, 1, 2, 3, 4, 5),
}
GOAL_ALIASES = {
    "build_muscle": "build_muscle", "muscle_gain": "build_muscle", "gain_muscle": "build_muscle",
    "build_strength": "build_strength", "strength": "build_strength",
    "lose_fat": "lose_fat", "lose_weight": "lose_fat", "weight_loss": "lose_fat",
    "body_recomposition": "body_recomposition", "recomposition": "body_recomposition",
    "tone_up": "body_recomposition", "toning": "body_recomposition",
    "improve_endurance": "improve_endurance", "endurance": "improve_endurance",
    "general_fitness": "general_fitness", "maintain": "general_fitness", "maintenance": "general_fitness",
}
EXPERIENCE_ALIASES = {
    "beginner": "beginner", "intermediate": "intermediate", "advanced": "advanced", "expert": "advanced"
}
EQUIPMENT_ALIASES = {
    "full_gym": "full_gym", "commercial_gym": "full_gym", "gym": "full_gym",
    "dumbbells": "dumbbells", "dumbbells_only": "dumbbells", "home_equipment": "dumbbells", "home_gym": "dumbbells",
    "bodyweight": "bodyweight", "no_equipment": "bodyweight", "home_workouts": "bodyweight",
}
STYLE_ALIASES = {
    "strength_training": "strength_training", "strength": "strength_training",
    "mixed": "mixed", "general": "mixed", "hiit": "hiit",
    "cardio": "cardio", "running": "running", "yoga": "yoga"
}
ALLOWED_EQUIPMENT = {
    "bodyweight": {"bodyweight"},
    "dumbbells": {"bodyweight", "dumbbell"},
    "full_gym": {"bodyweight", "dumbbell", "barbell", "machine", "cable", "bench", "pullup_bar"},
}
EXPERIENCE_LEVEL = {"beginner": 0, "intermediate": 1, "advanced": 2}

# Each list puts essential movement patterns first; later slots are filled if time permits.
SPLIT_TEMPLATES = {
    "full_body": [
        ["squat", "horizontal_push", "horizontal_pull", "hinge", "core", "vertical_push"],
        ["hinge", "horizontal_pull", "horizontal_push", "single_leg", "core", "vertical_push"],
        ["single_leg", "horizontal_push", "horizontal_pull", "squat", "core", "hinge"],
    ],
    "upper": [
        ["horizontal_push", "horizontal_pull", "vertical_push", "vertical_pull", "biceps", "triceps"],
        ["vertical_push", "horizontal_pull", "horizontal_push", "vertical_pull", "triceps", "biceps"],
    ],
    "lower": [
        ["squat", "hinge", "single_leg", "calves", "core"],
        ["hinge", "single_leg", "squat", "core", "calves"],
    ],
    "push": [["horizontal_push", "vertical_push", "triceps", "horizontal_push", "core"]],
    "pull": [["horizontal_pull", "vertical_pull", "biceps", "horizontal_pull", "core"]],
    "legs": [["squat", "hinge", "single_leg", "calves", "core"]],
}


def _key(value: Any) -> str:
    return str(value).strip().lower().replace(" ", "_").replace("-", "_")


def _normalize_choice(value: Any, mapping: Mapping[str, str], label: str) -> str:
    key = _key(value)
    if key not in mapping:
        raise ValueError(f"Unsupported {label}: {value!r}. Choose one of {sorted(set(mapping.values()))}.")
    return mapping[key]


def validate_profile(profile: Mapping[str, Any]) -> Dict[str, Any]:
    """Validate required inputs, normalize aliases and optional available_days."""
    if not isinstance(profile, Mapping):
        raise ValueError("User profile must be a JSON object.")
    required = ("goal", "experience", "days_per_week", "session_minutes", "equipment")
    missing = [k for k in required if k not in profile]
    if missing:
        raise ValueError("Missing required profile fields: " + ", ".join(missing))

    def whole_number(field: str, lower: int, upper: int) -> int:
        val = profile[field]
        if isinstance(val, bool) or not isinstance(val, int) or not lower <= val <= upper:
            raise ValueError(f"{field} must be an integer from {lower} to {upper}.")
        return val

    goal = _normalize_choice(profile["goal"], GOAL_ALIASES, "goal")
    experience = _normalize_choice(profile["experience"], EXPERIENCE_ALIASES, "experience")
    equipment = _normalize_choice(profile["equipment"], EQUIPMENT_ALIASES, "equipment")
    style = _normalize_choice(profile.get("workout_preference", "strength_training"), STYLE_ALIASES, "workout_preference")
    days = whole_number("days_per_week", 1, 6)
    minutes = whole_number("session_minutes", 20, 120)
    raw_available = profile.get("available_days")
    if raw_available is not None:
        if not isinstance(raw_available, list) or not raw_available:
            raise ValueError("available_days must be a nonempty list of weekday names.")
        available = []
        for raw_day in raw_available:
            key = str(raw_day).strip().lower()
            if key not in DAY_LOOKUP:
                raise ValueError(f"Unrecognized available day: {raw_day!r}.")
            available.append(DAY_LOOKUP[key])
        if len(set(available)) != len(available):
            raise ValueError("available_days cannot contain duplicates.")
        if len(available) < days:
            raise ValueError("Available days cannot be fewer than days_per_week.")
        available = tuple(sorted(available))
    else:
        available = None

    excluded = profile.get("excluded_exercises", [])
    if not isinstance(excluded, list) or any(not isinstance(x, str) for x in excluded):
        raise ValueError("excluded_exercises must be a list of names/IDs.")
    return {
        "goal": goal,
        "experience": experience,
        "days_per_week": days,
        "session_minutes": minutes,
        "equipment": equipment,
        "workout_preference": style,
        "available_days": available,
        "excluded_exercises": {_key(x) for x in excluded},
    }


def _choose_days(n: int, available: tuple[int, ...] | None) -> tuple[int, ...]:
    if available is None:
        return DEFAULT_DAYS[n]
    if len(available) == n:
        return available
    # Evenly spread the requested number of sessions over the circular 7-day week.
    def score(option: tuple[int, ...]) -> tuple[float, int, tuple[int, ...]]:
        gaps = [(option[(i + 1) % n] - option[i]) % 7 for i in range(n)]
        if n == 1:
            gaps = [7]
        spread = -sum((gap - 7 / n) ** 2 for gap in gaps)
        defaults = len(set(option) & set(DEFAULT_DAYS[n]))
        return (spread, defaults, tuple(-x for x in option))
    return max(combinations(available, n), key=score)


def _read_exercises() -> List[Dict[str, str]]:
    with EXERCISE_PATH.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    if not rows:
        raise RuntimeError("Exercise catalog is empty")
    if any(not {"id", "name", "movement", "muscle_group", "equipment", "difficulty"} <= set(row) for row in rows):
        raise RuntimeError("Exercise catalog must have id, name, movement, muscle_group, equipment, difficulty")
    return rows


def _plan_focuses(days: int, goal: str, style: str) -> tuple[str, list[str]]:
    if style == "yoga":
        return "yoga_mobility", ["mobility"] * days
    if goal == "improve_endurance" or style in {"running", "cardio"}:
        # A mix of aerobic conditioning and full-body resistance training.
        focuses = (["cardio", "full_body"] * ((days + 1) // 2))[:days]
        if days == 1:
            focuses = ["cardio"]
        return "endurance_hybrid", focuses
    if days <= 3:
        focuses = ["full_body"] * days
        split = "full_body"
    elif days == 4:
        focuses = ["upper", "lower", "upper", "lower"]
        split = "upper_lower"
    elif days == 5:
        focuses = ["upper", "lower", "full_body", "upper", "lower"]
        split = "upper_lower_full_body"
    else:
        focuses = ["push", "pull", "legs", "push", "pull", "legs"]
        split = "push_pull_legs"
    if style == "hiit":
        # Replace only the last strength day with a conditioning session for variety.
        focuses[-1] = "cardio"
        split += "_with_conditioning"
    return split, focuses


def _select_exercise(catalog: list[dict], movement: str, equipment: str, experience: str,
                     excluded: set[str], used_today: set[str], used_week: Counter) -> dict | None:
    allowed = ALLOWED_EQUIPMENT[equipment]
    max_level = EXPERIENCE_LEVEL[experience]
    choices = [
        item for item in catalog
        if item["movement"] == movement
        and set(item["equipment"].split("+")) <= allowed
        and EXPERIENCE_LEVEL[item["difficulty"]] <= max_level
        and item["id"] not in used_today
        and _key(item["name"]) not in excluded
        and _key(item["id"]) not in excluded
    ]
    if not choices:
        return None
    # Favor exercises that make sense for the selected training environment, while
    # still rotating movements within the week. Beginners lean toward accessible
    # variations; experienced gym users can receive loaded exercises.
    if equipment == "full_gym":
        preferred = ("machine", "dumbbell", "cable", "bodyweight", "barbell") if experience == "beginner" else ("barbell", "dumbbell", "cable", "machine", "bodyweight")
    elif equipment == "dumbbells":
        preferred = ("dumbbell", "bodyweight")
    else:
        preferred = ("bodyweight",)
    return min(choices, key=lambda item: (
        used_week[item["id"]],
        min((preferred.index(x) for x in item["equipment"].split("+") if x in preferred), default=len(preferred)),
        item["id"],
    ))


def _prescription(movement: str, goal: str, experience: str) -> tuple[int, str, int]:
    """Returns (sets, repetition string, rough minutes per set including rest)."""
    if movement == "core":
        return (2 if experience == "beginner" else 3, "20-40 sec", 2)
    if movement in {"biceps", "triceps", "calves"}:
        return (2 if experience == "beginner" else 3, "10-15", 2)
    compound = movement in {"squat", "hinge", "horizontal_push", "horizontal_pull", "vertical_push", "vertical_pull", "single_leg"}
    if goal == "build_strength" and compound:
        return (2 if experience == "beginner" else 3, "4-6" if experience != "beginner" else "6-10", 4)
    return (2 if experience == "beginner" else 3, "8-12", 3)


def _strength_session(catalog: list[dict], focus: str, variant: int, cfg: dict,
                      used_week: Counter) -> dict:
    movement_order = SPLIT_TEMPLATES[focus][variant % len(SPLIT_TEMPLATES[focus])]
    warmup = 5
    remaining = cfg["session_minutes"] - warmup
    chosen = []
    used_today: set[str] = set()
    for movement in movement_order[:5]:
        exercise = _select_exercise(catalog, movement, cfg["equipment"], cfg["experience"],
                                    cfg["excluded_exercises"], used_today, used_week)
        if exercise is None:
            continue
        sets, reps, mins_per_set = _prescription(movement, cfg["goal"], cfg["experience"])
        if cfg["session_minutes"] <= 30:
            # Short sessions prioritize two working sets on multiple movements.
            sets = 2
            mins_per_set = min(mins_per_set, 3)
        estimate = sets * mins_per_set
        if estimate > remaining:
            # Try fewer sets on a time-constrained day, retaining at least 2 sets.
            sets = max(2, min(sets, remaining // mins_per_set))
            estimate = sets * mins_per_set
        if estimate > remaining:
            continue
        chosen.append({
            "exercise_id": exercise["id"],
            "name": exercise["name"],
            "muscle_group": exercise["muscle_group"],
            "equipment": exercise["equipment"].split("+"),
            "sets": sets,
            "reps": reps,
            "estimated_minutes": estimate,
        })
        used_today.add(exercise["id"])
        used_week[exercise["id"]] += 1
        remaining -= estimate
    if len(chosen) < 2:
        raise ValueError(
            "Could not build a useful session with the supplied duration, equipment, and excluded exercises. "
            "Try a longer session or fewer exclusions."
        )
    return {"focus": focus, "estimated_minutes": cfg["session_minutes"] - remaining, "exercises": chosen}


def _special_session(focus: str, session_idx: int, cfg: dict) -> dict:
    minutes = cfg["session_minutes"]
    warmup = 5
    if focus == "cardio":
        if cfg["workout_preference"] == "hiit":
            name = "Low-impact intervals (work/recovery)"
        elif cfg["workout_preference"] == "running":
            name = "Easy run / run-walk intervals"
        else:
            name = "Brisk walk / easy cardio intervals" if session_idx % 2 == 0 else "Steady aerobic cardio"
        return {
            "focus": "cardio", "estimated_minutes": minutes,
            "exercises": [{
                "exercise_id": "cardio_session", "name": name,
                "muscle_group": "cardiovascular", "equipment": ["bodyweight"], "sets": 1,
                "reps": f"{minutes - warmup} min at comfortable, adjustable effort",
                "estimated_minutes": minutes - warmup,
            }],
        }
    return {
        "focus": "mobility", "estimated_minutes": minutes,
        "exercises": [{
            "exercise_id": "gentle_yoga_flow", "name": "Gentle yoga / mobility flow",
            "muscle_group": "mobility", "equipment": ["bodyweight"], "sets": 1,
            "reps": f"{minutes - warmup} min, self-paced",
            "estimated_minutes": minutes - warmup,
        }],
    }


def generate_workout(profile: Mapping[str, Any]) -> Dict[str, Any]:
    """Return a complete seven-day plan as JSON-serializable Python data.

    Required: goal, experience, days_per_week (1..6), session_minutes (20..120), equipment.
    Optional: workout_preference, available_days, excluded_exercises, week_start (Monday YYYY-MM-DD).
    """
    cfg = validate_profile(profile)
    week_start = profile.get("week_start")
    if week_start is not None:
        try:
            monday = date.fromisoformat(week_start)
        except (TypeError, ValueError):
            raise ValueError("week_start must be ISO date YYYY-MM-DD.") from None
        if monday.weekday() != 0:
            raise ValueError("week_start must be a Monday.")
    else:
        today = date.today()
        monday = today - timedelta(days=today.weekday())

    training_days = _choose_days(cfg["days_per_week"], cfg["available_days"])
    split, focuses = _plan_focuses(cfg["days_per_week"], cfg["goal"], cfg["workout_preference"])
    catalog = _read_exercises()
    used_week: Counter = Counter()
    variant_counts: Counter = Counter()
    calendar_days: list[dict] = []
    session_number = 0
    for i, name in enumerate(WEEKDAYS):
        item: dict[str, Any] = {
            "date": (monday + timedelta(days=i)).isoformat(),
            "day": name,
            "type": "rest",
            "focus": "rest",
            "estimated_minutes": 0,
            "exercises": [],
        }
        if i in training_days:
            focus = focuses[session_number]
            if focus in {"cardio", "mobility"}:
                session = _special_session(focus, session_number, cfg)
            else:
                variant = variant_counts[focus]
                session = _strength_session(catalog, focus, variant, cfg, used_week)
                variant_counts[focus] += 1
            item.update({"type": "workout", **session})
            session_number += 1
        calendar_days.append(item)
    return {
        "generator": "rule_based_v1",
        "week_start": monday.isoformat(),
        "plan_length_days": 7,
        "training_days_per_week": cfg["days_per_week"],
        "split": split,
        "days": calendar_days,
        "disclaimer": "Baseline demonstration plan; not medical advice. Adjust exercise selection and workload to individual ability.",
    }
