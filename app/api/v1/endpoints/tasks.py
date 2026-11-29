"""
Task CRUD Endpoints
====================
You should implement here:

- GET    /v1/tasks         -> list the current user's tasks
                              (optional filters: status, priority; pagination)
- POST   /v1/tasks         -> create a task owned by the current user
- GET    /v1/tasks/{id}    -> get one task
- PATCH  /v1/tasks/{id}    -> partially update a task
- DELETE /v1/tasks/{id}    -> delete a task (204 No Content)
- POST   /v1/tasks/{id}/assist -> the AI evaluates the task and returns an
                              action plan (`TaskAssistance`). Uses
                              app/services/task_assistant_service.py.
                              Same isolation rule: 404 for other users' tasks.

All routes must:
1. Require authentication (`Depends(get_current_user)`)
2. Only operate on tasks owned by the current user. Accessing a task that
   belongs to another user must return 404 (do not reveal it exists).
3. Use Pydantic schemas for request bodies and `response_model`.
4. Keep the route thin: business logic goes in app/services/task_service.py.
"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.assistance import TaskAssistance
from app.schemas.task import (
    TaskCreate,
    TaskPriority,
    TaskResponse,
    TaskStatus,
    TaskUpdate,
)
from app.services.task_service import (
    assist_task,
    create_task,
    delete_task,
    get_task,
    list_tasks,
    update_task,
)

router = APIRouter()


@router.get("", response_model=list[TaskResponse], status_code=status.HTTP_200_OK)
@router.get(
    "/",
    response_model=list[TaskResponse],
    status_code=status.HTTP_200_OK,
    include_in_schema=False,
)
async def get_tasks(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    status_filter: Annotated[TaskStatus | None, Query(alias="status")] = None,
    priority: Annotated[TaskPriority | None, Query()] = None,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    """Lista as tarefas pertencentes ao usuário autenticado."""
    return await list_tasks(
        db=db,
        user_id=current_user.id,
        status=status_filter,
        priority=priority,
        skip=skip,
        limit=limit,
    )


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
@router.post(
    "/",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
async def create_new_task(
    payload: TaskCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Cria uma nova tarefa vinculada ao usuário autenticado."""
    return await create_task(db=db, user_id=current_user.id, data=payload)


@router.get("/{id}", response_model=TaskResponse, status_code=status.HTTP_200_OK)
async def get_one_task(
    id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Busca uma tarefa específica pelo ID (apenas se pertencer ao usuário logado)."""
    return await get_task(db=db, user_id=current_user.id, task_id=id)


@router.patch("/{id}", response_model=TaskResponse, status_code=status.HTTP_200_OK)
async def update_one_task(
    id: UUID,
    payload: TaskUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Atualiza parcialmente uma tarefa do usuário autenticado."""
    return await update_task(db=db, user_id=current_user.id, task_id=id, data=payload)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_one_task(
    id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Remove uma tarefa pertencente ao usuário autenticado."""
    await delete_task(db=db, user_id=current_user.id, task_id=id)


@router.post(
    "/{id}/assist",
    response_model=TaskAssistance,
    status_code=status.HTTP_200_OK,
)
async def assist_one_task(
    id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Avalia uma tarefa do usuário e retorna um plano de execução estruturado."""
    return await assist_task(db=db, user_id=current_user.id, task_id=id)

