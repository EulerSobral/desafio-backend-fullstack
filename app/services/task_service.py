"""
Task Service (Business Logic)
==============================
You should implement here (all functions async, all scoped by user_id):

- create_task(db, user_id, data: TaskCreate) -> Task
- list_tasks(db, user_id, status=None, priority=None, skip=0, limit=20) -> list[Task]
- get_task(db, user_id, task_id) -> Task   (raise a "not found" error if missing
  or owned by another user)
- update_task(db, user_id, task_id, data: TaskUpdate) -> Task
- delete_task(db, user_id, task_id) -> None

This service is called by:
- Task CRUD endpoints (app/api/v1/endpoints/tasks.py)
- AI agent tools (app/agent/tools.py)

Keeping the logic here means the API and the agent share the same rules.
"""

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task
from app.schemas.task import TaskCreate, TaskPriority, TaskStatus, TaskUpdate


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
    return list(result.scalars().all())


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

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(task, field, value)

    await db.commit()
    await db.refresh(task)
    return task


async def delete_task(
    db: AsyncSession,
    user_id: UUID,
    task_id: UUID,
) -> None:
    task = await get_task(db, user_id, task_id)
    await db.delete(task)
    await db.commit()
