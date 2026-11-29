"""
Task Assistant Tests
=====================
Uses PydanticAI's `TestModel` and `FunctionModel` — tests do not call a real LLM.
"""

import asyncio
from pprint import pprint

from httpx import AsyncClient
import pytest
from pydantic_ai import capture_run_messages
from pydantic_ai.messages import ModelMessage, ModelResponse
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.models.test import TestModel

from app.agent.task_assistant import AssistantDeps, task_assistant
from app.models.task import PriorityEnum, StatusEnum, Task
from app.schemas.assistance import TaskAssistance

MOCK_ASSISTANCE_ARGS = {
    "summary": "Revisão do relatório financeiro trimestral do Comercial.",
    "complexity": "medium",
    "estimated_hours": 3.5,
    "suggested_priority": "high",
    "priority_reason": (
        "A tarefa é importante, mas há fechamento de comissão em andamento."
    ),
    "steps": [
        "Solicitar os balancetes consolidados ao time financeiro",
        "Cruzar receitas com o relatório de vendas do CRM",
        "Validar divergências e enviar parecer para a diretoria",
    ],
    "risks": ["Atraso na entrega dos dados consolidados pelo financeiro"],
    "clarifying_questions": [
        "Qual é o trimestre de referência e o prazo limite de entrega?",
        "Existe um template padrão para o parecer?",
    ],
}


def _make_mock_data() -> tuple[Task, list[Task]]:
    """Cria uma tarefa principal e tarefas relacionadas em memória (sem banco)."""
    target_task = Task(
        title="Revisar relatório financeiro trimestral",
        description=None,
        priority=PriorityEnum.URGENT,
        status=StatusEnum.PENDING,
        department="Comercial",
    )
    related_tasks = [
        Task(
            title="Fechar comissão de vendas de outubro",
            description="Planilha da equipe Sul",
            priority=PriorityEnum.HIGH,
            status=StatusEnum.IN_PROGRESS,
            department="Comercial",
        ),
        Task(
            title="Atualizar metas do Q4 no CRM",
            description=None,
            priority=PriorityEnum.MEDIUM,
            status=StatusEnum.PENDING,
            department="Comercial",
        ),
    ]
    return target_task, related_tasks


@pytest.mark.asyncio
async def test_task_assistant_mock_output() -> None:
    """Testa o agente task_assistant diretamente com TestModel (sem chamar LLM real)."""
    target_task, related_tasks = _make_mock_data()
    deps = AssistantDeps(task=target_task, related_tasks=related_tasks)

    custom_test_model = TestModel(custom_output_args=MOCK_ASSISTANCE_ARGS)

    with (
        capture_run_messages() as messages,
        task_assistant.override(model=custom_test_model),
    ):
        result = await task_assistant.run(
            "Evaluate this task and help me execute it.",
            deps=deps,
        )

    assert isinstance(result.output, TaskAssistance)
    assert result.output.complexity == "medium"
    assert result.output.estimated_hours == 3.5
    assert len(result.output.steps) == 3

    sent_text = str(messages)
    assert "Revisar relatório financeiro trimestral" in sent_text
    assert "Fechar comissão de vendas de outubro" in sent_text


async def test_assist_returns_structured_plan(
    async_client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    """POST /v1/tasks/{id}/assist returns 200 with structured TaskAssistance fields."""
    create_resp = await async_client.post(
        "/v1/tasks/",
        json={
            "title": "Revisar relatório financeiro trimestral",
            "priority": "urgent",
            "department": "Comercial",
        },
        headers=auth_headers,
    )
    task_id = create_resp.json()["id"]

    custom_test_model = TestModel(custom_output_args=MOCK_ASSISTANCE_ARGS)
    with task_assistant.override(model=custom_test_model):
        response = await async_client.post(
            f"/v1/tasks/{task_id}/assist", headers=auth_headers
        )

    assert response.status_code == 200
    data = response.json()
    assert data["summary"] == MOCK_ASSISTANCE_ARGS["summary"]
    assert data["complexity"] == "medium"
    assert data["estimated_hours"] == 3.5
    assert data["suggested_priority"] == "high"
    assert len(data["steps"]) == 3
    assert len(data["risks"]) == 1
    assert len(data["clarifying_questions"]) == 2


async def test_assist_other_user_task_returns_404(
    async_client: AsyncClient,
    auth_headers: dict[str, str],
    other_auth_headers: dict[str, str],
) -> None:
    """A user cannot request AI assistance on a task owned by another user (returns 404)."""
    create_other = await async_client.post(
        "/v1/tasks/",
        json={
            "title": "Auditoria interna do Usuário B",
            "priority": "high",
            "department": "Financeiro",
        },
        headers=other_auth_headers,
    )
    other_task_id = create_other.json()["id"]

    custom_test_model = TestModel(custom_output_args=MOCK_ASSISTANCE_ARGS)
    with task_assistant.override(model=custom_test_model):
        response = await async_client.post(
            f"/v1/tasks/{other_task_id}/assist", headers=auth_headers
        )

    assert response.status_code == 404


async def test_assist_context_contains_task_data(
    async_client: AsyncClient,
    auth_headers: dict[str, str],
    other_auth_headers: dict[str, str],
) -> None:
    """Context sent to the LLM includes target task + user's open same-dept tasks, excluding other users' tasks."""
    target_resp = await async_client.post(
        "/v1/tasks/",
        json={
            "title": "Implementar autenticação OAuth2",
            "description": "Suporte a login corporativo",
            "priority": "urgent",
            "department": "Engenharia",
        },
        headers=auth_headers,
    )
    target_id = target_resp.json()["id"]

    await async_client.post(
        "/v1/tasks/",
        json={
            "title": "Atualizar dependências do backend",
            "priority": "medium",
            "department": "Engenharia",
        },
        headers=auth_headers,
    )

    await async_client.post(
        "/v1/tasks/",
        json={
            "title": "Tarefa confidencial de outro usuário na Engenharia",
            "priority": "high",
            "department": "Engenharia",
        },
        headers=other_auth_headers,
    )

    custom_test_model = TestModel(custom_output_args=MOCK_ASSISTANCE_ARGS)
    with (
        capture_run_messages() as messages,
        task_assistant.override(model=custom_test_model),
    ):
        response = await async_client.post(
            f"/v1/tasks/{target_id}/assist", headers=auth_headers
        )

    assert response.status_code == 200
    sent_context = str(messages)
    assert "Implementar autenticação OAuth2" in sent_context
    assert "Suporte a login corporativo" in sent_context
    assert "Atualizar dependências do backend" in sent_context
    assert "Tarefa confidencial de outro usuário na Engenharia" not in sent_context


async def test_assist_handles_llm_failure(
    async_client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    """When the LLM fails during task assistance, the endpoint returns 503."""
    create_resp = await async_client.post(
        "/v1/tasks/",
        json={
            "title": "Planejar orçamento anual",
            "priority": "high",
            "department": "Financeiro",
        },
        headers=auth_headers,
    )
    task_id = create_resp.json()["id"]

    def _failing_model(
        messages: list[ModelMessage], info: AgentInfo
    ) -> ModelResponse:
        raise RuntimeError("Simulated LLM failure")

    with task_assistant.override(model=FunctionModel(_failing_model)):
        response = await async_client.post(
            f"/v1/tasks/{task_id}/assist", headers=auth_headers
        )

    assert response.status_code == 503
    assert "detail" in response.json()


if __name__ == "__main__":

    async def _run_cli_demo() -> None:
        target_task, related_tasks = _make_mock_data()
        deps = AssistantDeps(task=target_task, related_tasks=related_tasks)

        mock_model = TestModel(custom_output_args=MOCK_ASSISTANCE_ARGS)

        with (
            capture_run_messages() as messages,
            task_assistant.override(model=mock_model),
        ):
            result = await task_assistant.run(
                "Evaluate this task and help me execute it.",
                deps=deps,
            )

        print("\n=== CONTEXTO ENVIADO AO AGENTE (Instructions) ===")
        for msg in messages:
            for part in getattr(msg, "parts", []):
                if hasattr(part, "content"):
                    print(part.content)
            if hasattr(msg, "instructions") and msg.instructions:
                print(msg.instructions)

        print("\n=== RESPOSTA ESTRUTURADA VALIDADA (TaskAssistance) ===")
        pprint(result.output.model_dump(), sort_dicts=False)

    asyncio.run(_run_cli_demo())
