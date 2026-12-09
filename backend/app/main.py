from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from .schemas import EventBrief
from .orchestrator import run_planning

app=FastAPI(title="SYNORA API",description="Multi-agent event planning and assurance",version="0.1.0")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_credentials=False,allow_methods=["*"],allow_headers=["*"])
class SimulationRequest(BaseModel):
    brief: EventBrief
    scenario: str
@app.get("/health")
def health(): return {"status":"ok","service":"SYNORA API"}
@app.post("/api/plan")
def plan(brief: EventBrief):
    try: return run_planning(brief).model_dump()
    except Exception as exc: raise HTTPException(status_code=500,detail=f"Planning failed: {exc}") from exc
@app.post("/api/simulate")
def simulate(request: SimulationRequest):
    brief=request.brief.model_copy(deep=True); scenario=request.scenario.lower()
    if "budget" in scenario and ("reduce" in scenario or "cut" in scenario): brief.budget*=.8
    elif "guest" in scenario and ("increase" in scenario or "more" in scenario): brief.guest_count=int(brief.guest_count*1.2)+1
    else: brief.constraints.append("What-if scenario: "+request.scenario)
    return {"scenario":request.scenario,"result":run_planning(brief).model_dump()}
