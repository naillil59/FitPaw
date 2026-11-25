"""Backend-facing API.   pip3 install fastapi uvicorn
  uvicorn serve:app --port 8000      then open http://127.0.0.1:8000/docs to try it in the browser."""
from typing import List, Literal
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from config import *
from assembler import build_plan

app = FastAPI(title="Workout plan API")
app.state.predictor = None

class ProfileIn(BaseModel):
    gender: int = Field(ge=0, le=1, description="1=male, 0=female")
    age: int = Field(ge=13, le=90)
    weight_lb: float = Field(ge=70, le=500)
    height_in: float = Field(ge=48, le=84)
    activity_level: int = Field(ge=0, le=4)
    equipment: int = Field(ge=0, le=2, description="0 none, 1 home, 2 commercial gym")
    experience: int = Field(ge=0, le=2, description="0 beginner, 1 intermediate, 2 advanced")
    goals: List[Literal[tuple(GOALS)]] = Field(min_length=1)
    muscle_focus: List[Literal[tuple(MUSCLES)]] = []
    limitations: List[Literal[tuple(LIMITATIONS)]] = []
    days_available: int = Field(ge=2, le=7)
    session_minutes: int = Field(ge=15, le=120)

def get_predictor():
    if app.state.predictor is None:
        from predictor import TorchPredictor
        app.state.predictor = TorchPredictor()
    return app.state.predictor

@app.get("/health")
def health():
    return {"ok": True}

@app.post("/plan")
def make_plan(p: ProfileIn):
    profile = p.model_dump()
    out = build_plan(profile, get_predictor().predict(profile))
    if not out["meta"]["valid"]:
        raise HTTPException(500, {"message": "could not build a valid plan", "errors": out["meta"]["errors"]})
    return out
