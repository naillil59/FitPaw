# FitPaw Backend (FastAPI)

Generates a weekly workout plan from the user's goal.

`POST /workouts/generate` (requires `Authorization: Bearer <Supabase access token>`):
1. Reads the user's `Fitness` row (goal, equipment, workouts per week, activity level).
2. Sends the mapped profile to the ML service (`POST {ML_SERVICE_URL}/generate-workout`).
3. Stores the plan in Supabase, overwriting the user's previous plan.
4. Returns the 7-day plan plus `plan_id`.

`GET /workouts/current` returns the stored plan, rebuilt from the database. The mobile app uses the same two handlers under `/plan/generate` and `/plan/current`. `GET /health` is a liveness check.

## Setup

1. Run [sql/001_exercises_join.sql](sql/001_exercises_join.sql) once in the Supabase SQL editor. It turns `Exercises` into a join table so a day can have many exercises.
2. `cp .env.example .env` and fill in `SUPABASE_URL`, `SUPABASE_SERVICE_KEY` (secret / service_role key, server only), `ML_SERVICE_URL` and `CORS_ORIGINS`.
3. Run:
   ```bash
   pip install -r requirements.txt
   uvicorn app.main:app --port 8001
   ```
   or `docker build -t fitpaw-backend . && docker run --env-file .env -p 8001:8001 fitpaw-backend`.

The ML service (`machine-learning/api.py`) must be reachable at `ML_SERVICE_URL`. It has no authentication, so keep it on a private network.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

No network, Supabase or ML service is needed. Supabase and the ML call are mocked.

## How the data maps

| Need | Source |
|---|---|
| goal | `Fitness."Goals"`: first recognised item of the comma-separated list; unknown becomes `general_fitness` |
| equipment | `Fitness.equipment`: `none` → bodyweight, `free_weights` → dumbbells, `machines` → full_gym |
| days_per_week | `Fitness.workouts_per_week` (default 3, capped at 6) |
| experience | derived from `Fitness."Activity Level"` (≤2 beginner, 3 intermediate, ≥4 advanced) |
| session_minutes | `DEFAULT_SESSION_MINUTES` (not stored in the schema) |

**What a generate writes**
1. Each exercise is found or created by name in `Upper`, `Lower`, `Core` or `Cardio` (chest/back/shoulders/biceps/triceps → Upper; legs/glutes_hamstrings/calves → Lower; core → Core; cardio/mobility/other → Cardio).
2. The old plan is deleted (`Exercises`, then the day rows) and `Workout` is pointed at 7 new day ids. The first generate inserts `Workout` instead.
3. Each of `Monday`..`Sunday` gets one row (`reps`/`sets`/`rest` summary).
4. Each exercise becomes one `Exercises` row: `plan_id`, `day`, `day_wout_id`, `position`, `sets`, `reps`, and exactly one of `upper_id`/`lower_id`/`core_id`/`cardio_id`.

`Monday` links via `id`; the other day tables link via `wout_id`.

## Known limits

- `GET /workouts/current` rebuilds the plan from the tables, which don't store `focus`, `estimated_minutes` or `exercise_id`. These are derived: focus from the plan name, `exercise_id` from the exercise name, and minutes as sets x 3 (an approximation). `POST .../generate` returns the generator's exact values.
- The service key bypasses row-level security, so the backend's token check is the access control.
w in each of `Monday`..`Sunday` |

**Setup required (once):** run [sql/001_exercises_join.sql](sql/001_exercises_join.sql) in the Supabase SQL editor. It turns `Exercises` into a join table, because the original foreign keys (one `id` tied to all seven day tables) allowed at most one row per plan.

**What a generate writes**
1. Finds or creates each exercise in `Upper`, `Lower`, `Core` or `Cardio` by name (chest/back/shoulders/biceps/triceps → Upper; legs/glutes_hamstrings/calves → Lower; core → Core; cardio/mobility/other → Cardio).
2. Overwrites the user's plan: deletes the old `Exercises` and day rows, then points `Workout` at 7 new day ids (first generate inserts `Workout` instead).
3. Writes one row per day in `Monday`..`Sunday` (a `reps`/`sets`/`rest` summary).
4. Writes one `Exercises` row per exercise: `plan_id` (Workout), `day`, `day_wout_id` (the day's id), `position`, `sets`, `reps`, and exactly one of `upper_id`/`lower_id`/`core_id`/`cardio_id`.

The full plan JSON is also cached on disk and used by `GET /workouts/current`, because plan dates and split are not stored in the tables. `Monday` links via `id`; the other day tables link via `wout_id`.
