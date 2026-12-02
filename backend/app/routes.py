from fastapi import APIRouter, Depends, HTTPException, Query

from .auth import get_current_user_id
from .mapping import fitness_row_to_ml_request
from .ml_client import request_workout
from .repository import Repository, get_repository

router = APIRouter(prefix="/workouts", tags=["workouts"])
# The mobile app calls /plan/*; serve the same handlers there.
plan_router = APIRouter(prefix="/plan", tags=["plan"])


@router.post("/generate")
@plan_router.post("/generate")
def generate(
    week_start: str | None = Query(default=None, description="Monday YYYY-MM-DD; defaults to current week"),
    user_id: str = Depends(get_current_user_id),
    repo: Repository = Depends(get_repository),
):
    """1) read goal/profile from DB  2) send to ML  3) store plan  4) return it."""
    profile = repo.get_profile(user_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="No Fitness profile found for this user.")
    plan = request_workout(fitness_row_to_ml_request(profile, week_start))
    plan_id = repo.save_plan(user_id, profile, plan)
    return {**plan, "plan_id": plan_id}


@router.get("/current")
@plan_router.get("/current")
def current(user_id: str = Depends(get_current_user_id), repo: Repository = Depends(get_repository)):
    plan = repo.get_plan(user_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="No generated workout yet.")
    return plan
