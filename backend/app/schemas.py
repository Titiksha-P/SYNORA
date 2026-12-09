from typing import Literal
from pydantic import BaseModel, Field

class EventBrief(BaseModel):
    event_name: str = Field(min_length=2, max_length=120)
    event_type: str = "Corporate event"
    event_date: str
    guest_count: int = Field(ge=1, le=100000)
    budget: float = Field(gt=0)
    currency: str = "INR"
    location: str = "To be confirmed"
    priorities: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)

class Task(BaseModel):
    id: str
    title: str
    description: str = ""
    owner: str = "Unassigned"
    duration_minutes: int = Field(default=30, ge=1)
    start: str = "09:00"
    end: str = "09:30"
    depends_on: list[str] = Field(default_factory=list)
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    status: Literal["todo", "in_progress", "done"] = "todo"

class BudgetItem(BaseModel):
    category: str
    item: str
    amount: float = Field(ge=0)
    notes: str = ""

class Risk(BaseModel):
    id: str
    title: str
    severity: Literal["low", "medium", "high", "critical"]
    likelihood: Literal["low", "medium", "high"] = "medium"
    impact: str
    mitigation: str

class ScheduleBlock(BaseModel):
    id: str
    title: str
    start: str
    end: str
    owner: str = "Unassigned"

class EventPlan(BaseModel):
    event_summary: str
    assumptions: list[str] = Field(default_factory=list)
    objectives: list[str] = Field(default_factory=list)
    tasks: list[Task] = Field(default_factory=list)
    schedule: list[ScheduleBlock] = Field(default_factory=list)
    budget_items: list[BudgetItem] = Field(default_factory=list)
    risks: list[Risk] = Field(default_factory=list)
    contingency_notes: list[str] = Field(default_factory=list)

class ValidationIssue(BaseModel):
    code: str
    severity: Literal["info", "warning", "error"]
    message: str
    related_ids: list[str] = Field(default_factory=list)

class AgentAudit(BaseModel):
    agent: str
    action: str
    summary: str
    timestamp: str

class PlanResponse(BaseModel):
    plan: EventPlan
    total_budget: float
    remaining_budget: float
    budget_utilization: float
    validation_passed: bool
    issues: list[ValidationIssue]
    audit: list[AgentAudit]
    recovery_cycles: int = 0
    mode: Literal["gemini", "demo"]
