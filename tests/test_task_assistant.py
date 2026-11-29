"""
Task Assistant Tests
=====================
Use PydanticAI's `TestModel` — tests must NOT call a real LLM.
`TestModel` automatically generates an output that matches your
`TaskAssistance` schema.

You should implement here:
- test_assist_returns_structured_plan: POST /v1/tasks/{id}/assist returns
  200 with summary, complexity, steps, etc.
- test_assist_other_user_task_returns_404: a user cannot ask for help on
  another user's task
- test_assist_context_contains_task_data: the task data reaches the LLM.
  Tip: capture the messages sent to the model with `capture_run_messages`
  (from pydantic_ai import capture_run_messages) or `FunctionModel`, and
  assert the task title is in the instructions — and that data from other
  users is NOT
- test_assist_handles_llm_failure: returns a controlled error (e.g. 503)

Docs: https://ai.pydantic.dev/testing/
"""

import asyncio
from pprint import pprint

import pytest
from pydantic_ai import capture_run_messages
from pydantic_ai.models.test import TestModel

from app.agent.task_assistant import AssistantDeps, task_assistant
from app.models.task import PriorityEnum, StatusEnum, Task
from app.schemas.assistance import TaskAssistance


def _make_mock_data() -> tuple[Task, list[Task]]:
    """Cria uma tarefa principal e tarefas relacionadas em memória (sem banco)."""
    target_task = Task(
        title="Revisar relatório financeiro trimestral",
        description=None,  # Sem descrição para testar geração de perguntas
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

    custom_test_model = TestModel(
        custom_output_args={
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
    )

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

    # Verifica se o contexto dinâmico injetou o título da tarefa e as relacionadas
    sent_text = str(messages)
    assert "Revisar relatório financeiro trimestral" in sent_text
    assert "Fechar comissão de vendas de outubro" in sent_text


if __name__ == "__main__":

    async def _run_cli_demo() -> None:
        target_task, related_tasks = _make_mock_data()
        deps = AssistantDeps(task=target_task, related_tasks=related_tasks)

        mock_model = TestModel(
            custom_output_args={
                "summary": "Revisão do relatório financeiro trimestral do Comercial.",
                "complexity": "medium",
                "estimated_hours": 3.5,
                "suggested_priority": "high",
                "priority_reason": (
                    "Prioridade alta faz sentido devido ao impacto no fechamento."
                ),
                "steps": [
                    "1. Coletar planilha consolidada do trimestre",
                    "2. Auditar lançamentos e comissões do departamento Comercial",
                    "3. Emitir resumo executivo com inconsistências encontradas",
                ],
                "risks": ["Falta de descrição detalhada pode gerar retrabalho"],
                "clarifying_questions": [
                    "Qual trimestre específico deve ser revisado?",
                    "Quem deve aprovar o relatório final?",
                ],
            }
        )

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

