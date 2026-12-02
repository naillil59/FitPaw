from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .routes import router

if settings.dev_mode and settings.supabase_url:
    # DEV_MODE skips JWT verification; never allow it against a real database.
    raise RuntimeError("DEV_MODE must be off when SUPABASE_URL is set.")

app = FastAPI(title="FitPaw Backend", version="0.1.0")
app.add_middleware(
    CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"]
)
app.include_router(router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
