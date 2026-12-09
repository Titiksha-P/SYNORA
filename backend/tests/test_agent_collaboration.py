from app.schemas import EventBrief, EventPlan, ReviewResult
from app import agents

def valid_plan():
    return EventPlan.model_validate({
        "event_summary":"Test event",
        "tasks":[{"id":"t1","title":"Prepare","duration_minutes":30,"start":"09:00","end":"09:30"}],
        "schedule":[{"id":"s1","title":"Prepare","start":"09:00","end":"09:30"}],
        "budget_items":[{"category":"Venue","item":"Venue","amount":1000}],
    })

def test_reviewer_feedback_returns_to_workhorse(monkeypatch):
    calls={"workhorse":0,"reviewer":0}
    monkeypatch.setattr(agents,"_client",lambda: object())
    monkeypatch.setattr(agents,"mastermind",lambda client,brief: valid_plan())
    def workhorse(client,brief,plan,feedback):
        calls["workhorse"]+=1
        if calls["workhorse"]==2:
            assert any("reviewer" in item.lower() or "accessibility" in item.lower() for item in feedback)
        return plan
    def reviewer(client,brief,plan,issues):
        calls["reviewer"]+=1
        if calls["reviewer"]==1:
            return ReviewResult(verdict="revise",findings=["Accessibility plan is missing"],correction_requests=["Add an accessibility owner and step-free access check."])
        return ReviewResult(verdict="approve",findings=["Accessibility check is now addressed"],correction_requests=[])
    monkeypatch.setattr(agents,"workhorse",workhorse)
    monkeypatch.setattr(agents,"devil_advocate",reviewer)
    brief=EventBrief(event_name="Test Summit",event_date="2027-02-01",guest_count=50,budget=1000)
    plan,mode,review,cycles,audit=agents.run_agents(brief,max_recovery_cycles=2)
    assert mode=="gemini"
    assert review.verdict=="approve"
    assert cycles==1
    assert calls=={"workhorse":2,"reviewer":2}
    assert any(event[1]=="recovery_revision" for event in audit)

def test_recovery_is_bounded(monkeypatch):
    monkeypatch.setattr(agents,"_client",lambda: object())
    monkeypatch.setattr(agents,"mastermind",lambda client,brief: valid_plan())
    monkeypatch.setattr(agents,"workhorse",lambda client,brief,plan,feedback: plan)
    monkeypatch.setattr(agents,"devil_advocate",lambda client,brief,plan,issues: ReviewResult(verdict="revise",findings=["Still incomplete"],correction_requests=["Revise again."]))
    brief=EventBrief(event_name="Test Summit",event_date="2027-02-01",guest_count=50,budget=1000)
    _,_,review,cycles,audit=agents.run_agents(brief,max_recovery_cycles=2)
    assert cycles==2
    assert review.verdict=="revise"
    assert sum(event[1]=="recovery_revision" for event in audit)==2
