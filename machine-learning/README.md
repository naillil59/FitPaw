# FitPaw — ML Phase 1: Seven-Day Workout Generator

This directory contains a **working, rule-based MVP** that turns a fitness profile into exactly seven calendar days (training days + rest days). **It is not a trained neural network yet.** The code is designed so you can later swap in a model without changing the backend's input/output contract.

## 1. Try it locally (Python 3.10+)

No dependencies are needed for the generator itself.

```bash
cd machine-learning
python demo.py
```

Or run from Python:

```python
from generator import generate_workout

profile = {
    "goal": "build_muscle",
    "experience": "intermediate",
    "days_per_week": 3,
    "session_minutes": 60,
    "equipment": "full_gym",
}

plan = generate_workout(profile)
for day in plan["days"]:
    print(day["day"], day["type"], day["focus"])
```

## 2. Input contract

**Required** (JSON):

| Field | Type | Examples |
|---|---|---|
| `goal` | string | `build_muscle`, `build_strength`, `lose_fat`, `body_recomposition`, `improve_endurance`, `general_fitness` |
| `experience` | string | `beginner`, `intermediate`, `advanced` |
| `days_per_week` | integer | 1–6 |
| `session_minutes` | integer | 20–120 |
| `equipment` | string | `bodyweight`, `dumbbells`, `full_gym` |

**Optional:** `workout_preference` (`strength_training` default; also `mixed`, `hiit`, `running`, `cardio`, `yoga`), `available_days` (list of weekday names, if a user can only train on specific days), `excluded_exercises` (names or IDs), `week_start` (Monday `YYYY-MM-DD`; if absent, Monday of the current week).

Aliases `muscle_gain`, `lose_weight`, `tone_up`, `expert`, `no_equipment`, `commercial_gym`, and `dumbbells_only` are supported.

Age, height, weight, and activity level can still be saved in Supabase, but aren't needed to create the first workout plan. Do not compute BMI/BMR/TDEE for this MVP; these are not necessary for exercise choice.

## 3. Output contract

The generator returns a JSON-serializable Python dictionary:

```json
{
  "generator": "rule_based_v1",
  "week_start": "2026-12-07",
  "plan_length_days": 7,
  "training_days_per_week": 3,
  "split": "full_body",
  "days": [
    {
      "date": "2026-12-07",
      "day": "Monday",
      "type": "workout",
      "focus": "full_body",
      "estimated_minutes": 47,
      "exercises": [
        {
          "exercise_id": "barbell_back_squat",
          "name": "Barbell Back Squat",
          "muscle_group": "legs",
          "equipment": ["barbell"],
          "sets": 3,
          "reps": "8-12",
          "estimated_minutes": 9
        }
      ]
    }
  ]
}
```

The example above truncates `days` and `exercises`. The real response contains seven days. In each exercise, `equipment` is a list of required items (e.g., `["dumbbell", "bench"]`). `type` is either `workout` or `rest`; rest days have empty exercises. `estimated_minutes` is a rough allocation, not a precise physiological prediction.

## 4. Call it from the backend using HTTP (optional)

Install API-only dependencies and run:

```bash
pip install -r requirements-api.txt
uvicorn api:app --reload --port 8000
```

In a second shell:

```bash
curl -X POST http://127.0.0.1:8000/generate-workout \
  -H 'Content-Type: application/json' \
  -d @example_request.json
```

Expected response: HTTP 200 containing the seven-day plan. Invalid input returns HTTP 422 with a meaningful error.

**Security / integration:** The FastAPI service is an unauthenticated demonstration endpoint; do not expose it as-is on the public internet. In production, use a protected backend/Supabase Edge Function to authenticate the user, obtain their profile, call a secured model service, and save results with proper row-level security. Do not embed private keys in the Expo app.

## 5. Run tests

```bash
python -m unittest discover -p 'test_*.py' -v
```

The tests check seven-day schedules, planned workout counts, constraints for equipment and duration, user-selected weekdays, excluded exercises, basic variation, and input validation.

## 6. Team handoff

- **ML (Ryan + Aditi):** own `generator.py`, `exercises.csv`, and later trained model experiments.
- **Backend:** call `POST /generate-workout` or invoke the Python function; persist `days`, exercises, and plan metadata linked to the signed-in user.
- **Frontend:** send the agreed onboarding fields and display all seven days, with `rest` distinguished from `workout`.
- **Pet logic:** backend/frontend handles workout completion and adherence; not part of this generator.

## 7. Phase 2 ML (not implemented yet)

Collect or create *validated* labeled recommendations, create input encodings, train/evaluate a model for training parameters or exercise ranking, and compare to the rule-based baseline. Synthetic model output does not establish clinical efficacy or adherence accuracy. Keep deterministic rules to enforce equipment, availability, duration, and safety constraints even if a model is used.

## Limitations

This MVP is intentionally simple. A short curated exercise catalog (52 exercises) is included. Programming rules are demonstrative, not tailored to injuries, pregnancy, disabilities, medical restrictions, or rehabilitation. Do not treat the limited `excluded_exercises` option as injury screening. Users should stop any exercise that causes pain and seek qualified advice for medical limitations. Endurance/yoga preferences use simple generic sessions rather than specialized coaching. The generator plans one week and does not adapt to logged history yet.
