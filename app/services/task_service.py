"""
Task Service (Business Logic)
==============================
Encapsulates task CRUD operations scoped by `user_id` with structured logging.
"""

import logging
import time
from uuid import UUID

from fastapi import HTTPException, status
from pydantic_ai import NativeOutput
from pydantic_ai.models.test import TestModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.task_assistant import AssistantDeps, task_assistant
from app.config import settings
from app.models.task import StatusEnum, Task
from app.schemas.assistance import TaskAssistance
from app.schemas.task import TaskCreate, TaskPriority, TaskStatus, TaskUpdate

logger = logging.getLogger(__name__)



async def create_task(
    db: AsyncSession,
    user_id: UUID,
    data: TaskCreate,
) -> Task:
    new_task = Task(
        title=data.title,
        description=data.description,
        priority=data.priority,
        department=data.department,
        user_id=user_id,
    )
    db.add(new_task)
    await db.commit()
    await db.refresh(new_task)

    logger.info(
        "task_created",
        extra={
            "task_id": str(new_task.id),
            "user_id": str(user_id),
            "priority": new_task.priority.value,
            "status": new_task.status.value,
            "department": new_task.department,
        },
    )
    return new_task


async def list_tasks(
    db: AsyncSession,
    user_id: UUID,
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    skip: int = 0,
    limit: int = 20,
) -> list[Task]:
    stmt = select(Task).where(Task.user_id == user_id)

    if status is not None:
        stmt = stmt.where(Task.status == status)
    if priority is not None:
        stmt = stmt.where(Task.priority == priority)

    stmt = stmt.order_by(Task.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(stmt)
    tasks = list(result.scalars().all())

    logger.info(
        "tasks_listed",
        extra={
            "user_id": str(user_id),
            "count": len(tasks),
            "status_filter": status.value if status else None,
            "priority_filter": priority.value if priority else None,
            "skip": skip,
            "limit": limit,
        },
    )
    return tasks


async def get_task(
    db: AsyncSession,
    user_id: UUID,
    task_id: UUID,
) -> Task:
    result = await db.execute(
        select(Task).where(Task.id == task_id, Task.user_id == user_id)
    )
    task = result.scalar_one_or_none()

    if not task:
        logger.warning(
            "task_not_found",
            extra={
                "task_id": str(task_id),
                "user_id": str(user_id),
            },
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tarefa não encontrada",
        )

    return task


async def update_task(
    db: AsyncSession,
    user_id: UUID,
    task_id: UUID,
    data: TaskUpdate,
) -> Task:
    task = await get_task(db, user_id, task_id)

    updates = data.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(task, field, value)

    await db.commit()
    await db.refresh(task)

    logger.info(
        "task_updated",
        extra={
            "task_id": str(task.id),
            "user_id": str(user_id),
            "updated_fields": list(updates.keys()),
        },
    )
    return task


async def delete_task(
    db: AsyncSession,
    user_id: UUID,
    task_id: UUID,
) -> None:
    task = await get_task(db, user_id, task_id)
    await db.delete(task)
    await db.commit()

    logger.info(
        "task_deleted",
        extra={
            "task_id": str(task_id),
            "user_id": str(user_id),
        },
    )


async def assist_task(
    db: AsyncSession,
    user_id: UUID,
    task_id: UUID,
) -> TaskAssistance:
    """Carrega a tarefa do usuário, monta o contexto e executa o task_assistant."""
    task = await get_task(db=db, user_id=user_id, task_id=task_id)

    stmt = (
        select(Task)
        .where(
            Task.user_id == user_id,
            Task.department == task.department,
            Task.status != StatusEnum.COMPLETED,
            Task.id != task.id,
        )
        .order_by(Task.created_at.desc())
        .limit(5)
    )
    result = await db.execute(stmt)
    related_tasks = list(result.scalars().all())

    deps = AssistantDeps(task=task, related_tasks=related_tasks)
    start_time = time.perf_counter()

    try:
        use_native_json = (
            settings.LLM_MODEL != "test"
            and not isinstance(task_assistant.model, TestModel)
        )
        agent_result = await task_assistant.run(
            "Analise esta atividade de trabalho e gere o plano de organização em JSON.",
            deps=deps,
            output_type=NativeOutput(TaskAssistance) if use_native_json else TaskAssistance,
        )
    except Exception as exc:
        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
        logger.exception(
            "task_assistant_failed",
            extra={
                "task_id": str(task_id),
                "user_id": str(user_id),
                "duration_ms": duration_ms,
                "success": False,
                "error": str(exc),
            },
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Serviço de IA indisponível no momento. Tente novamente mais tarde.",
        ) from exc

    duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
    logger.info(
        "task_assistant_completed",
        extra={
            "task_id": str(task_id),
            "user_id": str(user_id),
            "duration_ms": duration_ms,
            "success": True,
        },
    )
    return agent_result.output
