import logging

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

    try:
        result = await agent.run(payload.message, deps=deps)
    except Exception as exc:
        logger.exception(
            "agent_execution_failed: %s",
            exc,
            extra={"user_id": str(current_user.id), "error": str(exc)},
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Serviço de IA indisponível no momento. Tente novamente mais tarde.",
        ) from exc

    return ChatResponse(
        reply=result.output,
        created_task=deps.created_task,
    )

