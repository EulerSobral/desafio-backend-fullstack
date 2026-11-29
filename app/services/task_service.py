"""
Task Service (Business Logic)
==============================
Encapsulates task CRUD operations scoped by `user_id` with structured logging.
"""

import logging
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task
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
