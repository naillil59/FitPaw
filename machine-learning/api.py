"""Optional FastAPI wrapper for FitPaw's Phase 1 generator.

Install: pip install -r requirements-api.txt
Run from this directory: uvicorn api:app --reload --port 8000
"""
from typing import Any, Dict

from fastapi import FastAPI, HTTPException
from generator import generate_workout

app = FastAPI(title="FitPaw Workout Generator", version="0.1.0")


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "generator": "rule_based_v1"}


@app.post("/generate-workout")
def create_workout(profile: Dict[str, Any]) -> Dict[str, Any]:
    try:
        return generate_workout(profile)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
