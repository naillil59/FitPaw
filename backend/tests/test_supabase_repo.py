"""Exercises SupabaseRepository and the JWT check with Supabase HTTP mocked."""
import httpx
import pytest
from fastapi import HTTPException

from app import auth, repository
from app.repository import SupabaseRepository

PLAN = {
    "split": "full_body", "week_start": "2026-12-07",
    "days": [
        {"type": "workout", "exercises": [
            {"name": "Squat", "muscle_group": "legs", "equipment": ["bodyweight"], "reps": "8-12", "sets": 3},
            {"name": "Push-up", "muscle_group": "chest", "equipment": ["bodyweight"], "reps": "10", "sets": 2}]},
        *[{"type": "rest", "exercises": []} for _ in range(6)],
    ],
}
PROFILE = {"id": "u1", "workout_id": "w1"}


@pytest.fixture
def db(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://x.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_KEY", "k")
    calls, state = [], {"existing": []}

    def fake(method, url, params=None, json=None, headers=None, timeout=None):
        calls.append((method, url.rsplit("/", 1)[1], params, json))
        table = url.rsplit("/", 1)[1]
        if method == "GET":
            body = state["existing"] if table == "Workout" else []
        elif method == "POST" and isinstance(json, list) and table != "Exercises":
            body = [{"id": f"id-{r['name']}", "name": r["name"]} for r in json]  # catalog inserts
        else:
            body = []
        return httpx.Response(200, json=body, request=httpx.Request(method, url))

    monkeypatch.setattr(repository.httpx, "request", fake)
    return calls, state


def _writes(calls, table, method="POST"):
    return [c[3] for c in calls if c[0] == method and c[1] == table]


def test_first_save_builds_whole_chain(db):
    calls, _ = db
    assert SupabaseRepository().save_plan("u1", PROFILE, PLAN) == "w1"
    # catalog rows land in the right category tables
    assert _writes(calls, "Lower")[0][0]["name"] == "Squat"
    assert _writes(calls, "Upper")[0][0]["name"] == "Push-up"
    # Workout points at 7 day ids; day rows use those ids
    workout = _writes(calls, "Workout")[0]
    monday = _writes(calls, "Monday")[0]
    assert monday == {"id": workout["monday"], "reps": 8, "sets": 5, "rest": False}
    tuesday = _writes(calls, "Tuesday")[0]
    assert tuesday["wout_id"] == workout["tuesday"] and tuesday["rest"] is True
    # exercise rows link catalog id -> day id -> plan
    ex = _writes(calls, "Exercises")[0]
    assert [e["position"] for e in ex] == [0, 1] and all(e["plan_id"] == "w1" for e in ex)
    assert all(e["day"] == "monday" and e["day_wout_id"] == workout["monday"] for e in ex)
    assert (ex[0]["lower_id"], ex[0]["upper_id"]) == ("id-Squat", None)
    assert (ex[1]["upper_id"], ex[1]["lower_id"]) == ("id-Push-up", None)
    assert ex[0]["core_id"] is None and ex[0]["cardio_id"] is None


def test_resave_overwrites_in_fk_order(db):
    calls, state = db
    state["existing"] = [{"wout_id": "w1", **{d: f"old-{d}" for d in repository.DAYS}}]
    SupabaseRepository().save_plan("u1", PROFILE, PLAN)
    seq = [(m, t) for m, t, *_ in calls if m in {"DELETE", "PATCH"}]
    assert seq[0] == ("DELETE", "Exercises")  # exercises before day rows
    assert seq[-1] == ("PATCH", "Workout")
    assert not _writes(calls, "Workout")  # updated, not re-inserted


def test_missing_workout_id_is_409(db):
    with pytest.raises(HTTPException) as e:
        SupabaseRepository().save_plan("u1", {"id": "u1"}, PLAN)
    assert e.value.status_code == 409


def test_auth_verifies_token(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://x.supabase.co")
    monkeypatch.setattr(auth.httpx, "get", lambda *a, **k: httpx.Response(200, json={"id": "u9"}, request=httpx.Request("GET", "http://x")))
    assert auth.get_current_user_id(authorization="Bearer t") == "u9"
    with pytest.raises(HTTPException) as e:
        auth.get_current_user_id(authorization=None)
    assert e.value.status_code == 401
    monkeypatch.setattr(auth.httpx, "get", lambda *a, **k: httpx.Response(401, json={}, request=httpx.Request("GET", "http://x")))
    with pytest.raises(HTTPException):
        auth.get_current_user_id(authorization="Bearer bad")


def test_get_plan_rebuilds_from_db(db):
    calls, state = db
    state["existing"] = [{"wout_id": "w1", "plan_name": "full_body week of 2026-11-30",
                          **{d: f"id-{d}" for d in repository.DAYS}}]
    repo = SupabaseRepository()
    original = repo._call

    def routed(method, table, params=None, body=None):
        if table == "Fitness":
            return [{"id": "u1", "workout_id": "w1"}]
        if table == "Exercises":
            return [{"day": "monday", "position": 0, "sets": 3, "reps": "8-12", "Lower": {
                "name": "Squat", "musc_wked": "legs", "equipment": "bodyweight"},
                "Upper": None, "Core": None, "Cardio": None}]
        if table == "Workout":
            return state["existing"]
        return [{"rest": False}]

    repo._call = routed
    plan = repo.get_plan("u1")
    assert plan["week_start"] == "2026-11-30" and plan["split"] == "full_body"
    assert [d["type"] for d in plan["days"]] == ["workout"] + ["rest"] * 6
    assert plan["days"][0]["exercises"][0] == {
        "name": "Squat", "muscle_group": "legs", "equipment": ["bodyweight"], "sets": 3, "reps": "8-12"}
    assert plan["days"][1]["date"] == "2026-12-01"
