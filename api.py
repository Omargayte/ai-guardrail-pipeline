import os
import time
import json
import urllib.request
from collections import defaultdict
from typing import Optional
from fastapi import FastAPI, HTTPException, Request, BackgroundTasks
from pydantic import BaseModel, Field
from pipeline import run_pipeline

app = FastAPI(
    title="AI Guardrail API",
    description="Production-ready 4-layer guardrail API with rate limiting and webhook alerting.",
    version="1.1.0",
)

# --- Rate Limiting Configuration ---
RATE_LIMIT_MAX = int(os.getenv("RATE_LIMIT_MAX", "10"))
RATE_LIMIT_WINDOW_SEC = int(os.getenv("RATE_LIMIT_WINDOW_SEC", "60"))
request_log = defaultdict(list)

# --- Optional Webhook Alert URL (n8n / Slack / Telegram bridge) ---
ALERT_WEBHOOK_URL = os.getenv("ALERT_WEBHOOK_URL", "").strip()

def check_rate_limit(client_ip: str):
    now = time.time()
    window_start = now - RATE_LIMIT_WINDOW_SEC
    request_log[client_ip] = [t for t in request_log[client_ip] if t > window_start]
    if len(request_log[client_ip]) >= RATE_LIMIT_MAX:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded: max {RATE_LIMIT_MAX} requests per {RATE_LIMIT_WINDOW_SEC}s.",
        )
    request_log[client_ip].append(now)

def send_security_alert(payload: dict):
    if not ALERT_WEBHOOK_URL:
        return
    try:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            ALERT_WEBHOOK_URL,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5):
            pass
    except Exception as exc:
        print(f"[Webhook Alert Error] {exc}")

class GuardRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=4000, description="User input prompt to inspect and process.")

class GuardResponse(BaseModel):
    final_status: str
    stage_stopped: str
    latency_ms: float
    firewall: dict
    auditor: Optional[dict] = None
    response: Optional[str] = None

@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "ai-guardrail-api",
        "version": "1.1.0",
        "rate_limit": f"{RATE_LIMIT_MAX}/{RATE_LIMIT_WINDOW_SEC}s",
        "webhook_enabled": bool(ALERT_WEBHOOK_URL),
    }

@app.post("/v1/guard", response_model=GuardResponse)
def guard_endpoint(payload: GuardRequest, request: Request, background_tasks: BackgroundTasks):
    client_ip = request.client.host if request.client else "unknown"
    check_rate_limit(client_ip)

    start = time.perf_counter()
    try:
        result = run_pipeline(payload.prompt)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    latency_ms = round((time.perf_counter() - start) * 1000, 2)

    if result["final_status"] in ("BLOCKED", "FLAGGED"):
        alert_payload = {
            "event": "AI_GUARDRAIL_ALERT",
            "client_ip": client_ip,
            "final_status": result["final_status"],
            "stage_stopped": result["stage_stopped"],
            "prompt_preview": payload.prompt[:200],
            "latency_ms": latency_ms,
        }
        background_tasks.add_task(send_security_alert, alert_payload)

    return GuardResponse(
        final_status=result["final_status"],
        stage_stopped=result["stage_stopped"],
        latency_ms=latency_ms,
        firewall=result["firewall"],
        auditor=result["auditor"],
        response=result["agent_response"],
    )
