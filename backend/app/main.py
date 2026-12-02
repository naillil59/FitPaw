from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .routes import plan_router, router

app = FastAPI(title="FitPaw Backend", version="1.0.0")
app.add_middleware(
    CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"]
)
app.include_router(router)
app.include_router(plan_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
