"""
Task Schemas
=============
Pydantic v2 models for task CRUD and for the AI agent tool validation.

You should implement here:
- TaskStatus and TaskPriority enums (reuse them in the SQLAlchemy model)
- TaskCreate: title (str, 3-200 chars), description (str | None),
  priority (TaskPriority, default medium), department (str)
- TaskUpdate: all fields optional (for PATCH), including status
- TaskResponse: all fields + id, status, created_at, updated_at
  (`from_attributes=True`)
- (Optional) TaskListResponse: items + pagination metadata (total, skip, limit)

`TaskCreate` is also used by the AI agent tool: the data extracted by the
LLM must pass through it before reaching the database.
""" 
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field

from app.models.task import PriorityEnum as TaskPriority
from app.models.task import StatusEnum as TaskStatus


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200, description="The task title")
    description: str | None = Field(default=None, description="Task description")
    priority: TaskPriority = Field(default=TaskPriority.MEDIUM, description="Task priority") 
    department: str = Field(..., description="Task department")


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200, description="The task title")
    description: str | None = Field(default=None, description="Task description")
    priority: TaskPriority | None = Field(default=None, description="Task priority")
    status: TaskStatus | None = Field(default=None, description="Task status")
    department: str | None = Field(default=None, description="Task department")


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str | None
    status: TaskStatus
    priority: TaskPriority
    department: str
    user_id: UUID
    created_at: datetime
    updated_at: datetime


class TaskListResponse(BaseModel):
    items: list[TaskResponse]
    total: int
    skip: int
    limit: int

