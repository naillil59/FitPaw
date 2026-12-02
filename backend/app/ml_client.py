import httpx
from fastapi import HTTPException

from .config import settings


def request_workout(profile: dict) -> dict:
    """POST the profile to the ML service and return its plan."""
    headers = {"X-ML-Secret": settings.ml_secret} if settings.ml_secret else {}
    try:
        resp = httpx.post(f"{settings.ml_url}/generate-workout", json=profile, headers=headers, timeout=30)
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"ML service unreachable at {settings.ml_url}.") from exc
    if resp.status_code == 422:
        raise HTTPException(status_code=422, detail=f"ML rejected profile: {resp.json().get('detail')}")
    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail=f"ML service error ({resp.status_code}).")
    return resp.json()
