import json
import os
import time
import urllib.request

from fastapi import FastAPI, HTTPException, Query, Request
from prometheus_client import Counter, Histogram, make_asgi_app

app = FastAPI(title="capstone-api" , version="0.1.0", description="API du fil rouge DevOps")

REQS = Counter("http_requests_total", "Requetes HTTP", ["method", "path", "status"])
LAT = Histogram("http_request_duration_seconds", "Latence HTTP", ["path"])


@app.middleware("http")
async def metrics_mw(request: Request, call_next):
    t0 = time.time()
    resp = await call_next(request)
    REQS.labels(request.method, request.url.path, str(resp.status_code)).inc()
    LAT.labels(request.url.path).observe(time.time() - t0)
    return resp


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    return {"ready": True}


@app.get("/predict")
def predict(x: float = 0.0):
    return {"input": x, "label": "positive" if x >= 0 else "negative"}


@app.get("/error")
def error():
    raise HTTPException(status_code=500, detail="erreur simulee (TP 9)")

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://ollama:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:1b")
OLLAMA_TIMEOUT_S = float(os.getenv("OLLAMA_TIMEOUT_S", "120"))
OLLAMA_NUM_PREDICT = int(os.getenv("OLLAMA_NUM_PREDICT", "128"))


def call_ollama(prompt: str) -> dict:
    """Appelle l'API /api/generate d'Ollama (sans streaming)."""
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0, "num_predict": OLLAMA_NUM_PREDICT},
    }
    request = urllib.request.Request(
        f"{OLLAMA_URL}/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=OLLAMA_TIMEOUT_S) as response:
        return json.loads(response.read())


@app.post("/ask")
def ask(prompt: str = Query(..., min_length=1, max_length=2000)):
    start = time.perf_counter()
    try:
        result = call_ollama(prompt)
    except TimeoutError:
        raise HTTPException(status_code=504, detail="LLM timeout") from None
    except (OSError, ValueError):
        raise HTTPException(status_code=503, detail="LLM unavailable") from None
    latency = time.perf_counter() - start
    eval_seconds = result.get("eval_duration", 0) / 1e9
    tokens_out = result.get("eval_count", 0)
    return {
        "model": OLLAMA_MODEL,
        "answer": result.get("response", ""),
        "latency_s": round(latency, 3),
        "tokens_in": result.get("prompt_eval_count", 0),
        "tokens_out": tokens_out,
        "tokens_per_s": round(tokens_out / eval_seconds, 1) if eval_seconds else None,
    }
app.mount("/metrics", make_asgi_app())
