import pytest
from app.schemas import EventBrief, EventPlan
from app.validation import validate_plan

@pytest.fixture
def brief():
    return EventBrief(event_name="Test Summit", event_date="2027-02-01", guest_count=50, budget=1000)

def base_plan(**overrides):
    data = {
        "event_summary": "Test event",
        "tasks": [{"id":"a","title":"Task A","duration_minutes":30,"start":"09:00","end":"09:30"}],
        "schedule": [{"id":"s1","title":"Block A","start":"09:00","end":"10:00"}],
        "budget_items": [{"category":"Venue","item":"Venue","amount":1000}],
    }
    data.update(overrides)
    return EventPlan.model_validate(data)

def codes(brief, plan):
    return {issue.code for issue in validate_plan(brief, plan)}

def test_valid_plan_has_no_issues(brief):
    assert codes(brief, base_plan()) == set()

def test_budget_over_limit(brief):
    plan = base_plan(budget_items=[{"category":"x","item":"x","amount":1001}])
    assert "BUDGET_OVER_LIMIT" in codes(brief, plan)

def test_budget_underallocated_warning(brief):
    plan = base_plan(budget_items=[{"category":"x","item":"x","amount":400}])
    assert "BUDGET_UNDERALLOCATED" in codes(brief, plan)

def test_unknown_dependency(brief):
    plan = base_plan(tasks=[{"id":"a","title":"A","depends_on":["missing"],"start":"09:00","end":"09:30"}])
    assert "UNKNOWN_DEPENDENCY" in codes(brief, plan)

def test_invalid_task_time(brief):
    plan = base_plan(tasks=[{"id":"a","title":"A","start":"25:00","end":"26:00"}])
    assert "INVALID_TASK_TIME" in codes(brief, plan)

def test_task_duration_mismatch(brief):
    plan = base_plan(tasks=[{"id":"a","title":"A","duration_minutes":90,"start":"09:00","end":"09:30"}])
    assert "TASK_DURATION_MISMATCH" in codes(brief, plan)

def test_invalid_schedule_time(brief):
    plan = base_plan(schedule=[{"id":"s1","title":"Bad","start":"10:00","end":"09:00"}])
    assert "INVALID_SCHEDULE_TIME" in codes(brief, plan)

def test_schedule_overlap(brief):
    plan = base_plan(schedule=[
        {"id":"s1","title":"A","start":"09:00","end":"10:00"},
        {"id":"s2","title":"B","start":"09:30","end":"10:30"}])
    assert "SCHEDULE_OVERLAP" in codes(brief, plan)

def test_dependency_cycle(brief):
    plan = base_plan(tasks=[
        {"id":"a","title":"A","depends_on":["b"]},
        {"id":"b","title":"B","depends_on":["a"]}])
    assert "DEPENDENCY_CYCLE" in codes(brief, plan)

def test_duplicate_task_ids(brief):
    plan = base_plan(tasks=[{"id":"a","title":"A"},{"id":"a","title":"Duplicate"}])
    assert "DUPLICATE_TASK_ID" in codes(brief, plan)

def test_duplicate_schedule_ids(brief):
    plan = base_plan(schedule=[
        {"id":"s","title":"A","start":"09:00","end":"10:00"},
        {"id":"s","title":"B","start":"10:00","end":"11:00"}])
    assert "DUPLICATE_SCHEDULE_ID" in codes(brief, plan)
