# FitPaw Backend (FastAPI)

`POST /workouts/generate` does this:

1. Reads the user's row from the `Fitness` table (goal, equipment, workouts per week, activity level).
2. Sends the mapped profile to the ML service (`POST {ML_SERVICE_URL}/generate-workout`).
3. Stores the plan.
4. Returns the generated 7-day plan, plus `plan_id`, to the frontend.

`GET /workouts/current` returns the last stored plan. `GET /health` is a liveness check.

## Run locally

```bash
# 1. ML service (terminal 1)
cd machine-learning && pip install -r requirements-api.txt && uvicorn api:app --port 8000

# 2. Backend (terminal 2)
cd FitPaw/backend
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
cp .env.example .env   # then set DEV_MODE=true and empty SUPABASE_URL for no-Supabase local dev
.venv/bin/uvicorn app.main:app --reload --port 8001

# 3. Try it
curl -X POST http://127.0.0.1:8001/workouts/generate
curl http://127.0.0.1:8001/workouts/current
```

With `SUPABASE_URL` empty and `DEV_MODE=true` (the commented dev block in `.env.example`), no Supabase is needed:
- A sample profile is used.
- The plan is saved under `backend/data/plans/`.
- Auth is skipped.
- Pass `-H 'X-User-Id: <uuid>'` to act as a different user.

To use real Supabase, set `SUPABASE_URL` and `SUPABASE_SERVICE_KEY` (server only) and set `DEV_MODE=false`. The frontend must then send `Authorization: Bearer <supabase access token>`.

## Tests

```bash
.venv/bin/python -m pytest -q
```

No network, Supabase or ML service is needed:
- `test_workouts.py`: route behaviour with the ML call mocked and the dev repository (goal mapping, generate then current, 502 when ML is down).
- `test_supabase_repo.py`: the Supabase writes (`Workout` plus the day tables, delete-then-patch on re-save) and the JWT check, with HTTP mocked.
- The ML example response is a fixture in `tests/fixtures/`.

## Deploy

```bash
docker build -t fitpaw-backend .
docker run --env-file .env -p 8001:8001 fitpaw-backend
```

Production needs `DEV_MODE=false`, the Supabase URL and service key, `ML_SERVICE_URL` pointing at a **private** ML service, and `CORS_ORIGINS` set to the frontend origin. The app refuses to start if `DEV_MODE` is on while `SUPABASE_URL` is set.

## How the schema is used

| Need | Source or target |
|---|---|
| goal | `Fitness."Goals"` (the first comma-separated item, normalised; unknown values become `general_fitness`) |
| equipment | `Fitness.equipment`: `none` → bodyweight, `free_weights` → dumbbells, `machines` → full_gym |
| days_per_week | `Fitness.workouts_per_week` (capped at 6, the ML maximum) |
| experience | derived from `Fitness."Activity Level"` (≤2 beginner, 3 intermediate, ≥4 advanced; assumption, since there is no experience column) |
| session_minutes | `DEFAULT_SESSION_MINUTES` (not in the schema) |
| stored plan | `Workout` row (`wout_id` = `Fitness.workout_id`) plus one row in each of `Monday`..`Sunday` |

**Setup required (once):** run [sql/001_exercises_join.sql](sql/001_exercises_join.sql) in the Supabase SQL editor. It turns `Exercises` into a join table, because the original foreign keys (one `id` tied to all seven day tables) allowed at most one row per plan.

**What a generate writes**
1. Finds or creates each exercise in `Upper`, `Lower`, `Core` or `Cardio` by name (chest/back/shoulders/biceps/triceps → Upper; legs/glutes_hamstrings/calves → Lower; core → Core; cardio/mobility/other → Cardio).
2. Overwrites the user's plan: deletes the old `Exercises` and day rows, then points `Workout` at 7 new day ids (first generate inserts `Workout` instead).
3. Writes one row per day in `Monday`..`Sunday` (a `reps`/`sets`/`rest` summary).
4. Writes one `Exercises` row per exercise: `plan_id` (Workout), `day`, `day_wout_id` (the day's id), `position`, `sets`, `reps`, and exactly one of `upper_id`/`lower_id`/`core_id`/`cardio_id`.

The full plan JSON is also cached on disk and used by `GET /workouts/current`, because plan dates and split are not stored in the tables. `Monday` links via `id`; the other day tables link via `wout_id`.
