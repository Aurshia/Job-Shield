import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="JobShield")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

OLLAMA_URL = "http://127.0.0.1:11434"

@app.get("/api/health")
def health():
    try:
        r = httpx.get(f"{OLLAMA_URL}/api/tags", timeout=2)
        ollama = "ok" if r.status_code == 200 else "error"
    except httpx.HTTPError:
        ollama = "unreachable"
    return {"status": "ok", "ollama": ollama}