"""
AI Agent Tools (Tool Calling)
==============================
Functions the PydanticAI agent can call autonomously.

Required:
- create_task_tool: receives the entities extracted by the LLM (title,
  priority, department, optional description), validates them with the
  `TaskCreate` schema and saves the task via `task_service.create_task`
  for the CURRENT user (`ctx.deps.user_id`).

Optional (diferencial):
- list_tasks_tool: lets the user ask "quais são minhas tarefas urgentes?"

Each tool must:
1. Have typed parameters and a clear docstring (PydanticAI sends the
   docstring and the parameter types to the LLM as the tool description)
2. Get the db session and user id from `ctx.deps` — NEVER from the LLM
3. Return a small structured result (dict or Pydantic model)

Example:
    from pydantic_ai import RunContext

    async def create_task_tool(
        ctx: RunContext["AgentDeps"],
        title: str,
        priority: TaskPriority,
        department: str,
        description: str | None = None,
    ) -> dict:
        \"\"\"Create a new task for the current user.\"\"\"
        data = TaskCreate(title=title, priority=priority, department=department,
                          description=description)
        task = await task_service.create_task(ctx.deps.db, ctx.deps.user_id, data)
        return {"task_id": str(task.id), "title": task.title}

Docs: https://ai.pydantic.dev/tools/
"""

from typing import Annotated, Any

from pydantic import Field
from pydantic_ai import RunContext

from app.schemas.task import TaskCreate, TaskPriority, TaskResponse, TaskStatus
from app.services import task_service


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


