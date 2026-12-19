import time
from typing import Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from pipeline import run_pipeline

app = FastAPI(
    title="AI Guardrail API",
    description="Production-ready 4-layer guardrail API defending LLM apps against prompt injection, jailbreaks, and policy violations.",
    version="1.0.0",
)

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
    return {"status": "ok", "service": "ai-guardrail-api"}

@app.post("/v1/guard", response_model=GuardResponse)
def guard_endpoint(payload: GuardRequest):
    start = time.perf_counter()
    try:
        result = run_pipeline(payload.prompt)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    latency_ms = round((time.perf_counter() - start) * 1000, 2)
    return GuardResponse(
        final_status=result["final_status"],
        stage_stopped=result["stage_stopped"],
        latency_ms=latency_ms,
        firewall=result["firewall"],
        auditor=result["auditor"],
        response=result["agent_response"],
    )
