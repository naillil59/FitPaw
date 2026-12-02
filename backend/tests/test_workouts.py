import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import ml_client, routes
from app.main import app
from app.mapping import fitness_row_to_ml_request, summarize_day
from app.repository import DevRepository

ML_EXAMPLE = Path(__file__).parent / "fixtures" / "ml_response.json"


@pytest.fixture(autouse=True)
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("DEV_MODE", "true")
    monkeypatch.setenv("SUPABASE_URL", "")
    monkeypatch.setenv("PLAN_DATA_DIR", str(tmp_path))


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


def test_generate_then_current(sent):
    c = TestClient(app)
    r = c.post("/workouts/generate")
    assert r.status_code == 200
    body = r.json()
    assert len(body["days"]) == 7 and body["plan_id"]
    assert sent[0]["goal"] == "build_muscle"  # goal came from the profile
    assert c.get("/workouts/current").json() == body


def test_current_404_before_generate():
    assert TestClient(app).get("/workouts/current").status_code == 404


def test_ml_down_gives_502(monkeypatch):
    monkeypatch.setenv("ML_SERVICE_URL", "http://127.0.0.1:1")
    assert TestClient(app).post("/workouts/generate").status_code == 502
