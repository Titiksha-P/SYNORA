from datetime import datetime, timezone
from .agents import run_agents
from .schemas import EventBrief, PlanResponse, AgentAudit, ValidationIssue
from .validation import validate_plan

MAX_RECOVERY_CYCLES = 2

def stamp():
    return datetime.now(timezone.utc).isoformat()

def run_planning(brief: EventBrief) -> PlanResponse:
    plan, mode, review, recovery_cycles, events = run_agents(brief, MAX_RECOVERY_CYCLES)
    issues = validate_plan(brief, plan)
    audit = [AgentAudit(agent=agent, action=action, summary=summary, timestamp=stamp())
             for agent, action, summary in events]
    if review.verdict != "approve":
        issues.append(ValidationIssue(code="REVIEWER_NOT_APPROVED", severity="error",
            message="Devil's Advocate did not approve the plan within the recovery limit.",
            related_ids=[]))
    audit.append(AgentAudit(agent="SYNORA Validator", action="validation_completed",
        summary=f"Final deterministic pass found {len(issues)} issue(s).", timestamp=stamp()))
    total = sum(item.amount for item in plan.budget_items)
    return PlanResponse(
        plan=plan, total_budget=round(total, 2),
        remaining_budget=round(brief.budget-total, 2),
        budget_utilization=round(total/brief.budget*100, 1),
        validation_passed=not any(item.severity == "error" for item in issues),
        issues=issues, audit=audit, recovery_cycles=recovery_cycles, mode=mode,
    )
