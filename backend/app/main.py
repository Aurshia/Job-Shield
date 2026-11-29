import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.analyze import router as analyze_router
from app.api.explain import router as explain_router
from app.api.history import router as history_router
from app.api.model_info import router as model_info_router
from app.core.config import settings
from app.ml import service

app = FastAPI(title="JobShield")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)

app.include_router(analyze_router)
app.include_router(explain_router)
app.include_router(history_router)
app.include_router(model_info_router)


@app.get("/api/health")
def health():
    try:
        r = httpx.get(f"{settings.ollama_url}/api/tags", timeout=2)
        ollama = "ok" if r.status_code == 200 else "error"
    except httpx.HTTPError:
        ollama = "unreachable"
    return {"status": "ok", "ollama": ollama, "model": service.model_status()}
