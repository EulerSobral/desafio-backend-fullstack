"""
Task CRUD Tests
================
Tests creating, validating, listing, filtering, updating, and deleting tasks.
"""

from httpx import AsyncClient

from app.models.user import User


async def test_create_task(
    async_client: AsyncClient, user: User, auth_headers: dict[str, str]
) -> None:
    """Authenticated user can create a task (201 Created)."""
    payload = {
        "title": "Preparar apresentação do Q4",
        "description": "Incluir indicadores de vendas e retenção",
        "priority": "high",
        "department": "Comercial",
    }
    response = await async_client.post(
        "/v1/tasks/", json=payload, headers=auth_headers
    )

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == payload["title"]
    assert data["description"] == payload["description"]
    assert data["priority"] == "high"
    assert data["status"] == "pending"
    assert data["department"] == "Comercial"
    assert data["user_id"] == str(user.id)
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


async def test_create_task_invalid_payload(
    async_client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    """Invalid request body (e.g. title shorter than 3 chars) returns 422."""
    invalid_payload = {
        "title": "Oi",
        "priority": "invalid_priority",
        "department": "TI",
    }
    response = await async_client.post(
        "/v1/tasks/", json=invalid_payload, headers=auth_headers
    )

    assert response.status_code == 422


async def test_list_tasks(
    async_client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    """GET /v1/tasks/ returns the authenticated user's tasks and supports filters."""
    await async_client.post(
        "/v1/tasks/",
        json={
            "title": "Tarefa Financeiro 1",
            "priority": "urgent",
            "department": "Financeiro",
        },
        headers=auth_headers,
    )
    await async_client.post(
        "/v1/tasks/",
        json={
            "title": "Tarefa RH 2",
            "priority": "low",
            "department": "RH",
        },
        headers=auth_headers,
    )

    response = await async_client.get("/v1/tasks/", headers=auth_headers)
    assert response.status_code == 200
    tasks = response.json()
    assert len(tasks) == 2
    titles = {t["title"] for t in tasks}
    assert titles == {"Tarefa Financeiro 1", "Tarefa RH 2"}

    filtered = await async_client.get(
        "/v1/tasks/?priority=urgent", headers=auth_headers
    )
    assert filtered.status_code == 200
    filtered_tasks = filtered.json()
    assert len(filtered_tasks) == 1
    assert filtered_tasks[0]["title"] == "Tarefa Financeiro 1"


async def test_update_task(
    async_client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    """PATCH /v1/tasks/{id} updates only the provided fields."""
    create_resp = await async_client.post(
        "/v1/tasks/",
        json={
            "title": "Configurar pipeline CI",
            "description": "Rodar ruff e pytest",
            "priority": "medium",
            "department": "Engenharia",
        },
        headers=auth_headers,
    )
    task_id = create_resp.json()["id"]

    patch_resp = await async_client.patch(
        f"/v1/tasks/{task_id}",
        json={"status": "in_progress", "priority": "high"},
        headers=auth_headers,
    )

    assert patch_resp.status_code == 200
    updated = patch_resp.json()
    assert updated["id"] == task_id
    assert updated["status"] == "in_progress"
    assert updated["priority"] == "high"
    assert updated["title"] == "Configurar pipeline CI"
    assert updated["description"] == "Rodar ruff e pytest"
    assert updated["department"] == "Engenharia"


async def test_delete_task(
    async_client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    """DELETE /v1/tasks/{id} removes the task (204) and subsequent GET returns 404."""
    create_resp = await async_client.post(
        "/v1/tasks/",
        json={
            "title": "Tarefa temporária",
            "priority": "low",
            "department": "Operações",
        },
        headers=auth_headers,
    )
    task_id = create_resp.json()["id"]

    delete_resp = await async_client.delete(
        f"/v1/tasks/{task_id}", headers=auth_headers
    )
    assert delete_resp.status_code == 204

    get_resp = await async_client.get(f"/v1/tasks/{task_id}", headers=auth_headers)
    assert get_resp.status_code == 404
