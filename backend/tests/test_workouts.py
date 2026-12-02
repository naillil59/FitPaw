import json
from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app import routes
from app.auth import get_current_user_id
from app.main import app
from app.mapping import fitness_row_to_ml_request, summarize_day
from app.repository import get_repository

ML_EXAMPLE = Path(__file__).parent / "fixtures" / "ml_response.json"


class FakeRepo:
    def __init__(self):
        self.saved = None
        self.profile = {"Goals": "build_muscle", "Activity Level": 3, "equipment": "machines",
                        "workouts_per_week": 3, "workout_id": "w1"}

    def get_profile(self, user_id):
        return self.profile

    def save_plan(self, user_id, profile, plan):
        self.saved = plan
        return profile["workout_id"]

    def get_plan(self, user_id):
        return {"plan_id": "w1", **self.saved} if self.saved else None


@pytest.fixture
def repo():
    r = FakeRepo()
    app.dependency_overrides[get_repository] = lambda: r
    app.dependency_overrides[get_current_user_id] = lambda: "user-1"
    yield r
    app.dependency_overrides.clear()


@pytest.fixture
def sent(monkeypatch):
    calls = []

    def fake(profile):
        calls.append(profile)
        return json.loads(ML_EXAMPLE.read_text())

    monkeypatch.setattr(routes, "request_workout", fake)
    return calls


def test_mapping():
    req = fitness_row_to_ml_request(
        {"Goals": "Build Muscle, lose fat", "Activity Level": 4, "equipment": "machines", "workouts_per_week": 7}
    )
    assert req["goal"] == "build_muscle" and req["equipment"] == "full_gym"
    assert req["days_per_week"] == 6 and req["experience"] == "advanced"
    assert fitness_row_to_ml_request({"Goals": "???"})["goal"] == "general_fitness"
    # values written by the app's onboarding screen
    for app_value, ml_value in {"stay_healthy": "general_fitness", "get_stronger": "build_strength",
                                "weight_loss": "weight_loss", "endurance": "endurance", "tone_up": "tone_up"}.items():
        assert fitness_row_to_ml_request({"Goals": app_value})["goal"] == ml_value
    assert fitness_row_to_ml_request({"Goals": "nonsense,get_stronger"})["goal"] == "build_strength"


def test_summarize_rest():
    assert summarize_day({"type": "rest", "exercises": []}) == {"reps": 0, "sets": 0, "rest": True}


def test_generate_then_current(repo, sent):
    c = TestClient(app)
    r = c.post("/workouts/generate")
    assert r.status_code == 200
    body = r.json()
    assert len(body["days"]) == 7 and body["plan_id"] == "w1"
    assert sent[0]["goal"] == "build_muscle"  # goal came from the profile
    assert repo.saved["days"] == body["days"]
    assert c.get("/workouts/current").json()["days"] == body["days"]


def test_no_profile_is_404(repo, sent):
    repo.profile = None
    assert TestClient(app).post("/workouts/generate").status_code == 404


def test_current_404_before_generate(repo):
    assert TestClient(app).get("/workouts/current").status_code == 404


def test_ml_down_gives_502(repo, monkeypatch):
    monkeypatch.setenv("ML_SERVICE_URL", "http://127.0.0.1:1")
    assert TestClient(app).post("/workouts/generate").status_code == 502


def test_requires_login():
    app.dependency_overrides.clear()
    assert TestClient(app).post("/workouts/generate").status_code in {401, 500}  # no token / not configured
