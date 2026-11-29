"""
Task Assistance Schemas
========================
Structured output of the task assistant agent (app/agent/task_assistant.py)
and response model of `POST /v1/tasks/{task_id}/assist`.

You should implement here:
- TaskAssistance:
    summary (str)                  -> what the task is about, in 1-2 sentences
    complexity (low/medium/high)
    estimated_hours (float, > 0)   -> rough effort estimate
    suggested_priority (TaskPriority) + priority_reason (str)
                                   -> does the current priority make sense?
    steps (list[str], 1 to 7 items) -> concrete action plan, in order
    risks (list[str])              -> what could go wrong / attention points
    clarifying_questions (list[str]) -> what is missing to do the task well

Use `Field(...)` with constraints and `description=` on each field:
PydanticAI sends the schema (including descriptions) to the LLM, so good
descriptions improve the output, and the constraints reject bad output.

Example:
    class TaskAssistance(BaseModel):
        summary: str = Field(description="One or two sentences about the task")
        steps: list[str] = Field(min_length=1, max_length=7,
                                 description="Concrete, ordered steps")
        ...
"""

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.task import TaskPriority


class TaskAssistance(BaseModel):
    """Analisa um plano de ação estruturado de tasks para ser retornado ao modelo"""

    summary: str = Field(
        ...,
        min_length=3,
        description="One or two sentences summarizing what the task is about.",
    )
    complexity: Literal["low", "medium", "high"] = Field(
        ...,
        description="Estimated complexity of the task: 'low', 'medium', or 'high'.",
    )
    estimated_hours: float = Field(
        ...,
        gt=0,
        description="Rough effort estimate in hours (must be greater than 0).",
    )
    suggested_priority: TaskPriority = Field(
        ...,
        description="Recommended priority for the task ('low', 'medium', 'high', 'urgent').",
    )
    priority_reason: str = Field(
        ...,
        min_length=3,
        description="Justification for whether the current priority makes sense.",
    )
    steps: list[str] = Field(
        ...,
        min_length=1,
        max_length=7,
        description="Concrete, ordered, actionable steps to execute the task.",
    )
    risks: list[str] = Field(
        default_factory=list,
        description="Potential risks, blockers, or attention points.",
    )
    clarifying_questions: list[str] = Field(
        default_factory=list,
        description="Questions to ask the user when task details are missing or vague.",
    )

    @field_validator("complexity", mode="before")
    @classmethod
    def normalize_complexity(cls, value: Any) -> Any:
        if isinstance(value, str):
            mapping = {
                "baixa": "low",
                "baixo": "low",
                "média": "medium",
                "media": "medium",
                "médio": "medium",
                "medio": "medium",
                "alta": "high",
                "alto": "high",
            }
            return mapping.get(value.strip().lower(), value.strip().lower())
        return value

    @field_validator("suggested_priority", mode="before")
    @classmethod
    def normalize_priority(cls, value: Any) -> Any:
        if isinstance(value, str):
            mapping = {
                "baixa": "low",
                "baixo": "low",
                "média": "medium",
                "media": "medium",
                "normal": "medium",
                "alta": "high",
                "alto": "high",
                "urgente": "urgent",
                "crítica": "urgent",
                "critica": "urgent",
            }
            return mapping.get(value.strip().lower(), value.strip().lower())
        return value

