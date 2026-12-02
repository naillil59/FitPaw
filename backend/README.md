# FitPaw Backend (FastAPI)

Generates a weekly workout plan from the user's goal. Everything is in one file, [main.py](main.py).

```
app ── POST /plan/generate ──▶ backend ── POST /generate-workout ──▶ ML service
app ◀──── plan + plan_id ───── (stored in Supabase first) ◀──────── 7-day plan
```

## Routes

- `POST /plan/generate` (requires `Authorization: Bearer <Supabase access token>`):
  1. Reads the user's `Fitness` row (goal, equipment, workouts per week, activity level).
  2. Sends the mapped profile to the ML service (`POST {ML_SERVICE_URL}/generate-workout`).
  3. Stores the plan in Supabase, overwriting the user's previous plan.
  4. Returns the 7-day plan plus `plan_id`. Optional query: `?week_start=YYYY-MM-DD` (a Monday).
- `GET /plan/current`: the stored plan, rebuilt from the database.
- `GET /health`: liveness check.

## Setup

1. The Supabase `Exercises` table must already be a join table (own `id`, plus `plan_id`, `day`, `day_wout_id`, `position`, `sets`, `reps` and one of `upper_id`/`lower_id`/`core_id`/`cardio_id` per row). This is already applied to the project.
2. `cp .env.example .env` and fill in `SUPABASE_URL`, `SUPABASE_SERVICE_KEY` (secret / service_role key, server only), `ML_SERVICE_URL` and `CORS_ORIGINS`.
3. Run:
   ```bash
   pip install -r requirements.txt
   uvicorn main:app --port 8001
   ```
   or `docker build -t fitpaw-backend . && docker run --env-file .env -p 8001:8001 fitpaw-backend`.

The ML service (`machine-learning/api.py`) must be reachable at `ML_SERVICE_URL`. It has no authentication, so keep it on a private network.

## How the data maps

| Need | Source |
|---|---|
| goal | `Fitness."Goals"`: first recognised item of the comma-separated list; unknown becomes `general_fitness` |
| equipment | `Fitness.equipment`: `none` → bodyweight, `free_weights` → dumbbells, `machines` → full_gym |
| days_per_week | `Fitness.workouts_per_week` (default 3, capped at 6) |
| experience | from `Fitness."Activity Level"` (≤2 beginner, 3 intermediate, ≥4 advanced) |
| session_minutes | fixed at 45 (not stored in the schema) |

**What a generate writes**
1. Each exercise is found or created by name in `Upper`, `Lower`, `Core` or `Cardio` (chest/back/shoulders/biceps/triceps → Upper; legs/glutes_hamstrings/calves → Lower; core → Core; cardio/mobility/other → Cardio).
2. The old plan is deleted (`Exercises`, then the day rows) and `Workout` is pointed at 7 new day ids. The first generate inserts `Workout` instead.
3. Each of `Monday`..`Sunday` gets one row (`reps`/`sets`/`rest` summary).
4. Each exercise becomes one `Exercises` row: `plan_id`, `day`, `day_wout_id`, `position`, `sets`, `reps`, and exactly one of `upper_id`/`lower_id`/`core_id`/`cardio_id`.

`Monday` links via `id`; the other day tables link via `wout_id`.

## Known limits

- `GET /plan/current` rebuilds the plan from the tables, which don't store `focus`, `estimated_minutes` or `exercise_id`. These are derived: focus from the plan name, `exercise_id` from the exercise name, minutes as sets x 3 (an approximation). `POST /plan/generate` returns the generator's exact values.
- The service key bypasses row-level security, so the backend's token check is the access control.
