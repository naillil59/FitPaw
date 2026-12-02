"""FitPaw backend in one file.

  app --POST /plan/generate--> this server --POST /generate-workout--> ML service
  app <-------- plan ---------- (stored in Supabase first) <---------- 7-day plan
"""
import os, re, uuid
from datetime import date, timedelta

import httpx
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()
SB_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SB_KEY = os.getenv("SUPABASE_SERVICE_KEY", "")
ML_URL = os.getenv("ML_SERVICE_URL", "http://127.0.0.1:8000").rstrip("/")
DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
UPPER = {"chest", "back", "shoulders", "biceps", "triceps"}
LOWER = {"legs", "glutes_hamstrings", "calves"}
GOALS = {"build_muscle", "weight_loss", "tone_up", "endurance", "general_fitness", "build_strength"}
GOAL_ALIAS = {"stay_healthy": "general_fitness", "get_stronger": "build_strength"}
EQUIPMENT = {"none": "bodyweight", "free_weights": "dumbbells", "machines": "full_gym"}

app = FastAPI(title="FitPaw Backend")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:8081").split(","),
                   allow_methods=["*"], allow_headers=["*"])


# ---------- helpers ----------
def sb(method, table, params=None, body=None):
    """One call to Supabase's REST API with the service key."""
    r = httpx.request(method, f"{SB_URL}/rest/v1/{table}", params=params, json=body, timeout=15,
                      headers={"apikey": SB_KEY, "Authorization": f"Bearer {SB_KEY}", "Prefer": "return=representation"})
    if r.status_code >= 400:
        raise HTTPException(502, f"Supabase {table}: {r.text[:200]}")
    return r.json() if r.content else []


def current_user(authorization: str = Header(None)) -> dict:
    """Check the app's Supabase token; return that user's Fitness row."""
    if not (authorization or "").lower().startswith("bearer "):
        raise HTTPException(401, "Missing bearer token.")
    r = httpx.get(f"{SB_URL}/auth/v1/user", timeout=10,
                  headers={"Authorization": authorization, "apikey": SB_KEY})
    if r.status_code != 200:
        raise HTTPException(401, "Invalid or expired token.")
    rows = sb("GET", "Fitness", {"id": f"eq.{r.json()['id']}", "select": "*"})
    if not rows:
        raise HTTPException(404, "No Fitness profile for this user.")
    return rows[0]


def to_ml_request(row: dict, week_start: str | None) -> dict:
    goal = next((g for p in str(row.get("Goals") or "").split(",")
                 if (g := GOAL_ALIAS.get(p.strip().lower(), p.strip().lower())) in GOALS), "general_fitness")
    level = row.get("Activity Level") or 1
    req = {"goal": goal,
           "experience": "beginner" if level <= 2 else "intermediate" if level == 3 else "advanced",
           "days_per_week": min(6, row.get("workouts_per_week") or 3),
           "session_minutes": 45,
           "equipment": EQUIPMENT.get(row.get("equipment"), "bodyweight")}
    return {**req, "week_start": week_start} if week_start else req


def table_for(muscle_group: str) -> str:
    return "Upper" if muscle_group in UPPER else "Lower" if muscle_group in LOWER else \
           "Core" if muscle_group == "core" else "Cardio"


def day_table(day: str) -> tuple[str, str]:
    return ("id", "Monday") if day == "monday" else ("wout_id", day.capitalize())  # schema quirk


# ---------- store / load ----------
def store(row: dict, plan: dict) -> str:
    wid = row["workout_id"]
    ids = {d: str(uuid.uuid4()) for d in DAYS}
    # 1. exercise catalog: find or create each exercise by name
    catalog: dict[tuple[str, str], str] = {}
    for ex in (e for d in plan["days"] for e in d["exercises"]):
        table = table_for(ex["muscle_group"])
        found = sb("GET", table, {"select": "id", "name": f"eq.{ex['name']}"})
        catalog[(table, ex["name"])] = found[0]["id"] if found else sb("POST", table, body={
            "name": ex["name"], "description": f"{ex['name']} - targets {ex['muscle_group']}.",
            "musc_wked": ex["muscle_group"], "equipment": ", ".join(ex["equipment"])})[0]["id"]
    # 2. overwrite the old plan (children first), then point Workout at new day ids
    old = sb("GET", "Workout", {"wout_id": f"eq.{wid}", "select": "*"})
    name = f"{plan['split']} week of {plan['week_start']}"
    if old:
        sb("DELETE", "Exercises", {"plan_id": f"eq.{wid}"})
        for d in DAYS:
            col, table = day_table(d)
            sb("DELETE", table, {col: f"eq.{old[0][d]}"})
        sb("PATCH", "Workout", {"wout_id": f"eq.{wid}"}, {**ids, "plan_name": name})
    else:
        sb("POST", "Workout", body={"wout_id": wid, **ids, "plan_name": name})
    # 3. one summary row per day, then one Exercises row per exercise
    links = []
    for d, day in zip(DAYS, plan["days"]):
        col, table = day_table(d)
        exs = day["exercises"]
        sb("POST", table, body={col: ids[d], "rest": not exs, "sets": sum(e["sets"] for e in exs),
                                "reps": int(re.match(r"\d+", exs[0]["reps"]).group()) if exs else 0})
        for pos, ex in enumerate(exs):
            t = table_for(ex["muscle_group"])
            links.append({"plan_id": wid, "day": d, "day_wout_id": ids[d], "position": pos,
                          "sets": ex["sets"], "reps": ex["reps"],
                          **{f"{c.lower()}_id": catalog[(t, ex["name"])] if c == t else None
                             for c in ("Upper", "Lower", "Core", "Cardio")}})
    if links:
        sb("POST", "Exercises", body=links)
    return wid


def load(row: dict) -> dict | None:
    wid = row["workout_id"]
    w = (sb("GET", "Workout", {"wout_id": f"eq.{wid}", "select": "*"}) or [None])[0]
    if not w:
        return None
    rows = sb("GET", "Exercises", {"plan_id": f"eq.{wid}", "order": "position",
                                   "select": "day,sets,reps,Upper(*),Lower(*),Core(*),Cardio(*)"})
    split, _, start = w["plan_name"].partition(" week of ")
    monday = date.fromisoformat(start)
    days = []
    for i, d in enumerate(DAYS):
        exs = []
        for r in (r for r in rows if r["day"] == d):
            c = next(r[t] for t in ("Upper", "Lower", "Core", "Cardio") if r[t])
            exs.append({"exercise_id": re.sub(r"\W+", "_", c["name"].lower()), "name": c["name"],
                        "muscle_group": c["musc_wked"], "equipment": c["equipment"].split(", "),
                        "sets": r["sets"], "reps": r["reps"], "estimated_minutes": r["sets"] * 3})
        days.append({"date": (monday + timedelta(days=i)).isoformat(), "day": d.capitalize(),
                     "type": "workout" if exs else "rest", "focus": split if exs else "rest",
                     "estimated_minutes": sum(e["estimated_minutes"] for e in exs), "exercises": exs})
    return {"plan_id": wid, "week_start": start, "split": split, "days": days}


# ---------- routes (the paths the app already calls) ----------
@app.post("/plan/generate")
def generate(week_start: str | None = Query(None), user: dict = Depends(current_user)):
    """goal from DB -> ML -> store -> return."""
    try:
        r = httpx.post(f"{ML_URL}/generate-workout", json=to_ml_request(user, week_start), timeout=30)
    except httpx.HTTPError:
        raise HTTPException(502, "ML service unreachable.")
    if r.status_code != 200:
        raise HTTPException(422 if r.status_code == 422 else 502, f"ML error: {r.text[:200]}")
    plan = r.json()
    return {**plan, "plan_id": store(user, plan)}


@app.get("/plan/current")
def current(user: dict = Depends(current_user)):
    plan = load(user)
    if not plan:
        raise HTTPException(404, "No generated workout yet.")
    return plan


@app.get("/health")
def health():
    return {"status": "ok"}
