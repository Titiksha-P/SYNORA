import json
import os
import time
from google import genai
from .schemas import EventBrief, EventPlan, ReviewResult

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
PROMPTS = {
    "Mastermind": """You are SYNORA Mastermind, the strategic event architect. Turn the brief into a coherent EventPlan. Define outcomes, assumptions, major workstreams, dependencies, a realistic schedule, itemized budget within the cap, and material risks. Do not claim bookings or confirmations. Return only JSON matching the supplied schema.""",
    "Workhorse": """You are SYNORA Workhorse, the operations and implementation agent. You are a collaborator, not a second independent planner: improve the Mastermind draft. Preserve its intent and the user's constraints. Make tasks executable, reconcile task durations with schedule windows, ensure dependencies exist and are acyclic, remove schedule collisions, balance the budget within the cap, and address every reviewer/validator correction. Return a complete EventPlan JSON only.""",
    "Devil's Advocate": """You are SYNORA Devil's Advocate, an adversarial assurance reviewer. Independently challenge the current plan against the brief. Check budget arithmetic/cap, feasibility, time windows, task dependencies, missing operational contingencies, and unsupported claims. Return JSON with verdict ('approve' only if fit to proceed, otherwise 'revise'), findings (short evidence-based points), and correction_requests (specific actionable edits). Do not approve to be agreeable."""
}

def _client():
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return None
    return genai.Client(api_key=key)

def _generate(client, role: str, payload: dict) -> dict:
    output_schema = ReviewResult if role == "Devil's Advocate" else EventPlan
    prompt = PROMPTS[role] + "\n\nReturn one JSON object only. Do not wrap the result in an additional key such as event_plan, plan, review, or result.\n"
    prompt += "\nCollaborative context (JSON):\n" + json.dumps(payload, ensure_ascii=False, default=str)
    response = None
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=prompt,
                config={"response_mime_type": "application/json", "response_schema": output_schema},
            )
            break
        except Exception as exc:
            message = str(exc).upper()
            transient = any(token in message for token in ("503", "429", "500", "502", "504", "UNAVAILABLE", "RESOURCE_EXHAUSTED", "INTERNAL"))
            if not transient or attempt == 2:
                raise
            time.sleep(1.5 * (attempt + 1))
    if response is None or not response.text:
        raise ValueError(f"{role} returned an empty response")
    value = json.loads(response.text)
    if not isinstance(value, dict):
        raise ValueError(f"{role} must return a JSON object")
    return value
def mastermind(client, brief: EventBrief) -> EventPlan:
    return EventPlan.model_validate(_generate(client, "Mastermind", {"brief": brief.model_dump()}))

def workhorse(client, brief: EventBrief, plan: EventPlan, feedback: list[str]) -> EventPlan:
    raw = _generate(client, "Workhorse", {
        "brief": brief.model_dump(), "mastermind_draft": plan.model_dump(),
        "devils_advocate_and_validator_feedback": feedback,
    })
    return EventPlan.model_validate(raw)

def devil_advocate(client, brief: EventBrief, plan: EventPlan, issues: list[dict]) -> ReviewResult:
    raw = _generate(client, "Devil's Advocate", {
        "brief": brief.model_dump(), "candidate_plan": plan.model_dump(),
        "deterministic_validation_issues": issues,
    })
    return ReviewResult.model_validate(raw)

def _demo_plan(brief: EventBrief) -> EventPlan:
    x = brief.budget
    return EventPlan(
        event_summary=f"{brief.event_type}: {brief.event_name} for {brief.guest_count} guests in {brief.location}.",
        assumptions=["Supplier quotes and venue availability are unconfirmed.", "Times are illustrative and require event-specific review."],
        objectives=["Deliver a coordinated guest experience", "Stay within the approved budget"],
        tasks=[
            {"id":"t1","title":"Confirm venue and access","owner":"Event lead","duration_minutes":60,"start":"09:00","end":"10:00","priority":"critical"},
            {"id":"t2","title":"Confirm suppliers","owner":"Operations","duration_minutes":60,"start":"10:00","end":"11:00","depends_on":["t1"],"priority":"high"},
            {"id":"t3","title":"Finalize run of show","owner":"Program lead","duration_minutes":90,"start":"11:00","end":"12:30","depends_on":["t1"],"priority":"high"},
            {"id":"t4","title":"Readiness walkthrough","owner":"Event lead","duration_minutes":60,"start":"12:30","end":"13:30","depends_on":["t2","t3"],"priority":"critical"}],
        schedule=[
            {"id":"s1","title":"Venue setup","start":"09:00","end":"10:00","owner":"Operations"},
            {"id":"s2","title":"Supplier coordination","start":"10:00","end":"11:00","owner":"Operations"},
            {"id":"s3","title":"Program rehearsal","start":"11:00","end":"12:30","owner":"Program lead"},
            {"id":"s4","title":"Readiness walkthrough","start":"12:30","end":"13:30","owner":"Event lead"}],
        budget_items=[
            {"category":"Venue","item":"Venue and utilities","amount":round(x*.30,2)},
            {"category":"Catering","item":"Food and beverages","amount":round(x*.30,2)},
            {"category":"Production","item":"Audio visual and staging","amount":round(x*.15,2)},
            {"category":"People","item":"Staff and coordination","amount":round(x*.10,2)},
            {"category":"Contingency","item":"Reserve","amount":round(x-sum(round(x*p,2) for p in (.30,.30,.15,.10)),2)}],
        risks=[
            {"id":"r1","title":"Supplier delay","severity":"high","likelihood":"medium","impact":"Late delivery may delay setup.","mitigation":"Confirm delivery windows and backup suppliers."},
            {"id":"r2","title":"Attendance variance","severity":"medium","likelihood":"medium","impact":"Guest changes affect seating and catering.","mitigation":"Set RSVP cutoff and retain capacity buffer."},
            {"id":"r3","title":"Technical failure","severity":"high","likelihood":"low","impact":"AV failure may interrupt the program.","mitigation":"Rehearse and prepare backup equipment."}],
        contingency_notes=["Keep a decision-maker available during setup.", "Protect contingency funds until suppliers are confirmed."])

def _demo_workhorse(brief: EventBrief, plan: EventPlan, feedback: list[str]) -> EventPlan:
    # Deterministic collaboration fallback: preserve the strategy and make the
    # requested budget correction when the validator identifies an overrun.
    total = sum(item.amount for item in plan.budget_items)
    if total > brief.budget and total:
        scale = brief.budget / total
        for item in plan.budget_items:
            item.amount = round(item.amount * scale, 2)
        drift = round(brief.budget - sum(item.amount for item in plan.budget_items), 2)
        if plan.budget_items:
            plan.budget_items[-1].amount = round(plan.budget_items[-1].amount + drift, 2)
    return plan

def run_agents(brief: EventBrief, max_recovery_cycles: int = 2):
    client = _client()
    if client is None:
        plan = _demo_plan(brief)
        plan = _demo_workhorse(brief, plan, [])
        return plan, "demo", ReviewResult(verdict="approve", findings=["Deterministic demo agents completed the shared draft/review sequence."], correction_requests=[]), 0, [
            ("Mastermind", "strategy_created", "Created the strategic event draft."),
            ("Workhorse", "execution_refined", "Refined tasks, schedule and budget against the shared brief."),
            ("Devil's Advocate", "approved", "Reviewed the candidate plan and found no blocking issues."),
        ]

    plan = mastermind(client, brief)
    audit = [("Mastermind", "strategy_created", "Created the initial strategy and structured plan.")]
    plan = workhorse(client, brief, plan, [])
    audit.append(("Workhorse", "execution_refined", "Turned the strategy into an operational draft and reconciled constraints."))
    recovery_cycles = 0
    review = ReviewResult(verdict="revise", findings=[], correction_requests=[])
    while True:
        issues = validate_for_agent(brief, plan)
        review = devil_advocate(client, brief, plan, [item.model_dump() for item in issues])
        audit.append(("Devil's Advocate", review.verdict, "; ".join(review.findings + review.correction_requests)[:700] or "Review completed."))
        blocking = [f"{item.code}: {item.message}" for item in issues if item.severity == "error"]
        warnings = [f"{item.code}: {item.message}" for item in issues if item.severity == "warning"]
        feedback = blocking + warnings + review.correction_requests
        if review.verdict == "approve" and not blocking:
            break
        if recovery_cycles >= max_recovery_cycles:
            break
        recovery_cycles += 1
        plan = workhorse(client, brief, plan, feedback)
        audit.append(("Workhorse", "recovery_revision", f"Applied reviewer/validator feedback in recovery cycle {recovery_cycles}."))
    return plan, "gemini", review, recovery_cycles, audit

def validate_for_agent(brief: EventBrief, plan: EventPlan):
    from .validation import validate_plan
    return validate_plan(brief, plan)
