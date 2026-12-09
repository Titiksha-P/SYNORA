from datetime import datetime
from .schemas import EventBrief, EventPlan, ValidationIssue

def minutes(value: str):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.strptime(value, "%H:%M")
        if parsed.strftime("%H:%M") != value:
            return None
        return parsed.hour * 60 + parsed.minute
    except ValueError:
        return None

def validate_plan(brief: EventBrief, plan: EventPlan) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    total = sum(item.amount for item in plan.budget_items)
    if total > brief.budget + 0.01:
        issues.append(ValidationIssue(code="BUDGET_OVER_LIMIT", severity="error",
            message=f"Allocated {total:.2f} exceeds budget {brief.budget:.2f}."))
    if total < brief.budget * .5:
        issues.append(ValidationIssue(code="BUDGET_UNDERALLOCATED", severity="warning",
            message="Less than half the budget is allocated; confirm whether costs are missing."))

    task_ids = [task.id for task in plan.tasks]
    duplicate_ids = sorted({item for item in task_ids if task_ids.count(item) > 1})
    if duplicate_ids:
        issues.append(ValidationIssue(code="DUPLICATE_TASK_ID", severity="error",
            message="Task IDs must be unique.", related_ids=duplicate_ids))
    ids = set(task_ids)
    for task in plan.tasks:
        for dep in task.depends_on:
            if dep not in ids:
                issues.append(ValidationIssue(code="UNKNOWN_DEPENDENCY", severity="error",
                    message=f"{task.title} depends on unknown task {dep}.", related_ids=[task.id, dep]))
        start, end = minutes(task.start), minutes(task.end)
        if start is None or end is None or end <= start:
            issues.append(ValidationIssue(code="INVALID_TASK_TIME", severity="error",
                message=f"Invalid time interval for {task.title}.", related_ids=[task.id]))
        elif end - start < task.duration_minutes:
            issues.append(ValidationIssue(code="TASK_DURATION_MISMATCH", severity="warning",
                message=f"{task.title} has less scheduled time than its estimated duration.", related_ids=[task.id]))

    schedule_ids = [block.id for block in plan.schedule]
    duplicate_schedule_ids = sorted({item for item in schedule_ids if schedule_ids.count(item) > 1})
    if duplicate_schedule_ids:
        issues.append(ValidationIssue(code="DUPLICATE_SCHEDULE_ID", severity="error",
            message="Schedule block IDs must be unique.", related_ids=duplicate_schedule_ids))
    for index, first in enumerate(plan.schedule):
        start_a, end_a = minutes(first.start), minutes(first.end)
        if start_a is None or end_a is None or end_a <= start_a:
            issues.append(ValidationIssue(code="INVALID_SCHEDULE_TIME", severity="error",
                message=f"Invalid schedule interval for {first.title}.", related_ids=[first.id]))
            continue
        for second in plan.schedule[index + 1:]:
            start_b, end_b = minutes(second.start), minutes(second.end)
            if start_b is not None and end_b is not None and end_b > start_b and max(start_a, start_b) < min(end_a, end_b):
                issues.append(ValidationIssue(code="SCHEDULE_OVERLAP", severity="error",
                    message=f"{first.title} overlaps with {second.title}.", related_ids=[first.id, second.id]))

    graph = {task.id: task.depends_on for task in plan.tasks}
    visiting: set[str] = set()
    visited: set[str] = set()
    def visit(node: str) -> bool:
        if node in visiting:
            return True
        if node in visited:
            return False
        visiting.add(node)
        for dependency in graph.get(node, []):
            if dependency in graph and visit(dependency):
                return True
        visiting.remove(node)
        visited.add(node)
        return False
    if any(visit(node) for node in graph if node not in visited):
        issues.append(ValidationIssue(code="DEPENDENCY_CYCLE", severity="error",
            message="Task dependencies contain a cycle."))
    return issues
