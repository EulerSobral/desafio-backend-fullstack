"""
AI Agent Tools (Tool Calling)
==============================
Functions the PydanticAI agent can call autonomously, with structured logging.
"""

import logging
from typing import Annotated, Any

from pydantic import Field
from pydantic_ai import RunContext

from app.schemas.task import TaskCreate, TaskPriority, TaskResponse, TaskStatus
from app.services import task_service

logger = logging.getLogger(__name__)


async def create_task_tool(
    ctx: RunContext[Any],
    title: Annotated[
        str,
        Field(min_length=3, max_length=200, description="The task title (3-200 chars)"),
    ],
    department: Annotated[
        str,
        Field(min_length=1, max_length=100, description="Task department"),
    ],
    priority: TaskPriority = TaskPriority.MEDIUM,
    description: str | None = None,
) -> dict:
    """Cria uma nova task para um usuário autenticado"""
    data = TaskCreate(
        title=title,
        priority=priority,
        department=department,
        description=description,
    )
    async with ctx.deps.db_lock:
        task = await task_service.create_task(ctx.deps.db, ctx.deps.user_id, data)
    ctx.deps.created_task = TaskResponse.model_validate(task)

    logger.info(
        "agent_tool_create_task_called",
        extra={
            "tool": "create_task_tool",
            "user_id": str(ctx.deps.user_id),
            "task_id": str(task.id),
            "priority": task.priority.value,
            "department": task.department,
        },
    )

    return {
        "task_id": str(task.id),
        "title": task.title,
        "priority": task.priority.value,
        "department": task.department,
        "status": task.status.value,
    }


async def list_tasks_tool(
    ctx: RunContext[Any],
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
) -> list[dict]:
    """Lista todas as tasks que pertcem a um usuário"""
    async with ctx.deps.db_lock:
        tasks = await task_service.list_tasks(
            ctx.deps.db,
            ctx.deps.user_id,
            status=status,
            priority=priority,
        )

    logger.info(
        "agent_tool_list_tasks_called",
        extra={
            "tool": "list_tasks_tool",
            "user_id": str(ctx.deps.user_id),
            "status_filter": status.value if status else None,
            "priority_filter": priority.value if priority else None,
            "returned_count": len(tasks),
        },
    )

    return [
        {
            "task_id": str(t.id),
            "title": t.title,
            "priority": t.priority.value,
            "status": t.status.value,
            "department": t.department,
        }
        for t in tasks
    ]
