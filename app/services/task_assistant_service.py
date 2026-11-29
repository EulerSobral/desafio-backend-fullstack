"""
Task Assistant Service
=======================
Builds the context and runs the task assistant agent.
"""

import logging
import time
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.task_assistant import AssistantDeps, task_assistant
from app.models.task import StatusEnum, Task
from app.schemas.assistance import TaskAssistance
from app.services.task_service import get_task

logger = logging.getLogger(__name__)


async def assist_task(
    db: AsyncSession,
    user_id: UUID,
    task_id: UUID,
) -> TaskAssistance:
    """Carrega a tarefa do usuário, monta o contexto complementar e executa o task_assistant."""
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
        agent_result = await task_assistant.run(
            "Evaluate this task and help me execute it.",
            deps=deps,
        )
    except Exception as exc:
        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
        logger.exception(
            "task_assistant_failed: %s",
            exc,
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
