"""
AI Chat Endpoint Tests
=======================
Uses PydanticAI's `TestModel` and `FunctionModel` so tests never call a real LLM API.
"""

from httpx import AsyncClient
from pydantic_ai.messages import ModelMessage, ModelResponse
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.models.test import TestModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.agent import agent
from app.models.task import Task
from app.models.user import User


async def test_chat_requires_auth(async_client: AsyncClient) -> None:
    """Unauthenticated POST /v1/chat request returns 401."""
    response = await async_client.post(
        "/v1/chat",
        json={"message": "Crie uma tarefa urgente para o Comercial"},
    )
    assert response.status_code == 401


async def test_chat_creates_task(
    async_client: AsyncClient,
    db_session: AsyncSession,
    user: User,
    auth_headers: dict[str, str],
) -> None:
    """Chat endpoint runs the agent with TestModel and persists a task for the current user."""
    test_model = TestModel(call_tools=["create_task_tool"])

    with agent.override(model=test_model):
        response = await async_client.post(
            "/v1/chat",
            json={
                "message": (
                    "Cadastre uma tarefa urgente chamada 'Revisar relatório "
                    "financeiro' para o departamento Comercial"
                )
            },
            headers=auth_headers,
        )

    assert response.status_code == 200
    data = response.json()
    assert "reply" in data
    assert isinstance(data["reply"], str)
    assert data["created_task"] is not None
    assert data["created_task"]["user_id"] == str(user.id)

    result = await db_session.execute(
        select(Task).where(Task.user_id == user.id)
    )
    user_tasks = list(result.scalars().all())
    assert len(user_tasks) == 1
    assert str(user_tasks[0].id) == data["created_task"]["id"]


async def test_chat_handles_llm_failure(
    async_client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    """When the LLM provider raises an error, POST /v1/chat returns a controlled 503 response."""

    def _failing_model(
        messages: list[ModelMessage], info: AgentInfo
    ) -> ModelResponse:
        raise RuntimeError("Simulated LLM provider outage")

    with agent.override(model=FunctionModel(_failing_model)):
        response = await async_client.post(
            "/v1/chat",
            json={"message": "Crie uma tarefa para o Financeiro"},
            headers=auth_headers,
        )

    assert response.status_code == 503
    assert "detail" in response.json()
