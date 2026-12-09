from datetime import datetime, timezone
from .agents import create_plan
from .schemas import EventBrief, PlanResponse, AgentAudit
from .validation import validate_plan

MAX_RECOVERY_CYCLES=2

def stamp(): return datetime.now(timezone.utc).isoformat()

def run_planning(brief: EventBrief):
    plan,mode,review=create_plan(brief)
    audit=[AgentAudit(agent="Mastermind",action="strategy_created",summary="Converted the event brief into a structured strategy.",timestamp=stamp()),AgentAudit(agent="Workhorse",action="execution_plan_created",summary="Created operational tasks, schedule and budget.",timestamp=stamp()),AgentAudit(agent="Devil's Advocate",action=str(review.get("verdict","reviewed")),summary="Independent review: "+"; ".join(map(str,review.get("correction_requests",[])))[:600],timestamp=stamp())]
    issues=validate_plan(brief,plan)
    if mode=="gemini" and review.get("verdict")!="approve":
        from .schemas import ValidationIssue
        issues.append(ValidationIssue(code="REVIEWER_REQUESTED_REVISION",severity="warning",message="Reviewer requested changes. Inspect audit notes before execution."))
    audit.append(AgentAudit(agent="SYNORA Validator",action="validation_completed",summary=f"Deterministic checks found {len(issues)} issue(s).",timestamp=stamp()))
    total=sum(x.amount for x in plan.budget_items)
    return PlanResponse(plan=plan,total_budget=round(total,2),remaining_budget=round(brief.budget-total,2),budget_utilization=round(total/brief.budget*100,1),validation_passed=not any(x.severity=="error" for x in issues),issues=issues,audit=audit,recovery_cycles=0,mode=mode)
