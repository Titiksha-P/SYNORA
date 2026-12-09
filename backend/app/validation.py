from datetime import datetime
from .schemas import EventBrief, EventPlan, ValidationIssue

def minutes(value: str):
    try:
        t = datetime.strptime(value, "%H:%M")
        return t.hour * 60 + t.minute
    except (TypeError, ValueError):
        return None

def validate_plan(brief: EventBrief, plan: EventPlan):
    issues = []
    total = sum(x.amount for x in plan.budget_items)
    if total > brief.budget:
        issues.append(ValidationIssue(code="BUDGET_OVER_LIMIT", severity="error", message=f"Allocated {total:.2f} exceeds budget {brief.budget:.2f}."))
    if total < brief.budget * .5:
        issues.append(ValidationIssue(code="BUDGET_UNDERALLOCATED", severity="warning", message="Less than half the budget is allocated; confirm whether costs are missing."))
    ids = {t.id for t in plan.tasks}
    for task in plan.tasks:
        for dep in task.depends_on:
            if dep not in ids:
                issues.append(ValidationIssue(code="UNKNOWN_DEPENDENCY", severity="error", message=f"{task.title} depends on unknown task {dep}.", related_ids=[task.id, dep]))
        start, end = minutes(task.start), minutes(task.end)
        if start is None or end is None or end <= start:
            issues.append(ValidationIssue(code="INVALID_TASK_TIME", severity="error", message=f"Invalid time interval for {task.title}.", related_ids=[task.id]))
        elif end-start < task.duration_minutes:
            issues.append(ValidationIssue(code="TASK_DURATION_MISMATCH", severity="warning", message=f"{task.title} has less scheduled time than its estimated duration.", related_ids=[task.id]))
    for i, a in enumerate(plan.schedule):
        a0, a1 = minutes(a.start), minutes(a.end)
        if a0 is None or a1 is None or a1 <= a0:
            issues.append(ValidationIssue(code="INVALID_SCHEDULE_TIME", severity="error", message=f"Invalid schedule interval for {a.title}.", related_ids=[a.id])); continue
        for b in plan.schedule[i+1:]:
            b0, b1 = minutes(b.start), minutes(b.end)
            if b0 is not None and b1 is not None and max(a0,b0) < min(a1,b1):
                issues.append(ValidationIssue(code="SCHEDULE_OVERLAP", severity="error", message=f"{a.title} overlaps with {b.title}.", related_ids=[a.id,b.id]))
    graph = {t.id:t.depends_on for t in plan.tasks}; visiting=set(); visited=set()
    def visit(node):
        if node in visiting: return True
        if node in visited: return False
        visiting.add(node)
        if any(dep in graph and visit(dep) for dep in graph.get(node, [])): return True
        visiting.remove(node); visited.add(node); return False
    if any(visit(n) for n in graph if n not in visited):
        issues.append(ValidationIssue(code="DEPENDENCY_CYCLE", severity="error", message="Task dependencies contain a cycle."))
    return issues
