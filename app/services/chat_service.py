"""
Chat Service
=============
Runs the PydanticAI chat agent and logs structured telemetry for every invocation.
"""

import logging
import time

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.agent import AgentDeps, agent
from app.models.user import User
from app.schemas.chat import ChatRequest, ChatResponse

logger = logging.getLogger(__name__)


async def chat_with_agent(
    payload: ChatRequest,
    current_user: User,
    db: AsyncSession,
) -> ChatResponse:
    """Envia mensagem ao agente de IA e retorna a resposta e eventual tarefa criada."""
    deps = AgentDeps(db=db, user_id=current_user.id)
    start_time = time.perf_counter()

    logger.info(
        "chat_agent_started",
        extra={
            "user_id": str(current_user.id),
            "message_length": len(payload.message),
        },
    )

    try:
        result = await agent.run(payload.message, deps=deps)
    except Exception as exc:
        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
        logger.exception(
            "chat_agent_failed",
            extra={
                "user_id": str(current_user.id),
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
    created_task_id = str(deps.created_task.id) if deps.created_task else None

    logger.info(
        "chat_agent_completed",
        extra={
            "user_id": str(current_user.id),
            "duration_ms": duration_ms,
            "created_task_id": created_task_id,
            "success": True,
        },
    )

    return ChatResponse(
        reply=result.output,
        created_task=deps.created_task,
    )
