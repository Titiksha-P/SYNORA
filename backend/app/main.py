import os
import logging
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .schemas import EventBrief
from .orchestrator import run_planning

logger = logging.getLogger(__name__)

def _safe_provider_error(exc: Exception) -> str:
    message = str(exc).replace(os.getenv("GEMINI_API_KEY", ""), "[REDACTED]")[:300]
    return f"{type(exc).__name__}: {message}"

app = FastAPI(title="SYNORA API", description="Collaborative multi-agent event planning and assurance", version="0.2.0")
origins = [item.strip() for item in os.getenv("FRONTEND_ORIGINS", "").split(",") if item.strip()]
if origins:
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=False,
                       allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

class SimulationRequest(BaseModel):
    brief: EventBrief
    scenario: str = Field(min_length=3, max_length=500)

@app.get("/health")
def health():
    return {"status": "ok", "service": "SYNORA API", "version": "0.2.0"}

@app.post("/api/plan")
def plan(brief: EventBrief):
    try:
        return run_planning(brief).model_dump()
    except Exception as exc:
        logger.exception("SYNORA_PLAN_PROVIDER_FAILURE type=%s message=%s", type(exc).__name__, str(exc).replace(os.getenv("GEMINI_API_KEY", ""), "[REDACTED]")[:500])
        # Keep provider/internal details out of public HTTP responses.
        raise HTTPException(status_code=502, detail="Planning provider failed: " + _safe_provider_error(exc)) from exc

@app.post("/api/simulate")
def simulate(request: SimulationRequest):
    brief = request.brief.model_copy(deep=True)
    scenario = request.scenario.lower()
    if "budget" in scenario and ("reduce" in scenario or "cut" in scenario):
        brief.budget *= 0.8
    elif "guest" in scenario and ("increase" in scenario or "more" in scenario):
        brief.guest_count = min(100000, int(brief.guest_count * 1.2) + 1)
    else:
        brief.constraints.append("What-if scenario: " + request.scenario)
    try:
        return {"scenario": request.scenario, "result": run_planning(brief).model_dump()}
    except Exception as exc:
        logger.exception("SYNORA_SIMULATION_PROVIDER_FAILURE type=%s message=%s", type(exc).__name__, str(exc).replace(os.getenv("GEMINI_API_KEY", ""), "[REDACTED]")[:500])
        raise HTTPException(status_code=502, detail="Scenario simulation failed: " + _safe_provider_error(exc)) from exc

static_dir = Path(__file__).resolve().parent / "static"
if static_dir.exists() and (static_dir / "index.html").exists():
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="frontend")
