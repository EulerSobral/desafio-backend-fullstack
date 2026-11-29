"""
Per-User Isolation Tests
=========================
Ensures a user can never list, view, modify, or delete another user's tasks.
"""

from httpx import AsyncClient


async def test_user_cannot_list_other_user_tasks(
    async_client: AsyncClient,
    auth_headers: dict[str, str],
    other_auth_headers: dict[str, str],
) -> None:
    """User A's task list never contains tasks created by User B."""
    await async_client.post(
        "/v1/tasks/",
        json={
            "title": "Tarefa exclusiva do Usuário A",
            "priority": "medium",
            "department": "TI",
        },
        headers=auth_headers,
    )
    await async_client.post(
        "/v1/tasks/",
        json={
            "title": "Tarefa secreta do Usuário B",
            "priority": "urgent",
            "department": "Financeiro",
        },
        headers=other_auth_headers,
    )

    resp_a = await async_client.get("/v1/tasks/", headers=auth_headers)
    assert resp_a.status_code == 200
    tasks_a = resp_a.json()
    assert len(tasks_a) == 1
    assert tasks_a[0]["title"] == "Tarefa exclusiva do Usuário A"


async def test_user_cannot_get_other_user_task(
    async_client: AsyncClient,
    auth_headers: dict[str, str],
    other_auth_headers: dict[str, str],
) -> None:
    """GET /v1/tasks/{id_of_B} requested by User A returns 404."""
    create_b = await async_client.post(
        "/v1/tasks/",
        json={
            "title": "Tarefa privada do Usuário B",
            "priority": "high",
            "department": "Jurídico",
        },
        headers=other_auth_headers,
    )
    task_b_id = create_b.json()["id"]

    get_as_a = await async_client.get(
        f"/v1/tasks/{task_b_id}", headers=auth_headers
    )
    assert get_as_a.status_code == 404


async def test_user_cannot_update_or_delete_other_user_task(
    async_client: AsyncClient,
    auth_headers: dict[str, str],
    other_auth_headers: dict[str, str],
) -> None:
    """PATCH and DELETE on User B's task by User A return 404 and leave the task intact."""
    create_b = await async_client.post(
        "/v1/tasks/",
        json={
            "title": "Contrato Confidencial B",
            "description": "Original",
            "priority": "urgent",
            "department": "Jurídico",
        },
        headers=other_auth_headers,
    )
    task_b_id = create_b.json()["id"]

    patch_as_a = await async_client.patch(
        f"/v1/tasks/{task_b_id}",
        json={"title": "Adulterado pelo Usuário A", "status": "completed"},
        headers=auth_headers,
    )
    assert patch_as_a.status_code == 404

    delete_as_a = await async_client.delete(
        f"/v1/tasks/{task_b_id}", headers=auth_headers
    )
    assert delete_as_a.status_code == 404

    verify_b = await async_client.get(
        f"/v1/tasks/{task_b_id}", headers=other_auth_headers
    )
    assert verify_b.status_code == 200
    task_b_data = verify_b.json()
    assert task_b_data["title"] == "Contrato Confidencial B"
    assert task_b_data["description"] == "Original"
    assert task_b_data["status"] == "pending"
