"""
Task Model (Core Business Entity)
===================================
This file defines the Task SQLAlchemy model.

Use app/models/user.py as a reference for the SQLAlchemy 2.0 typed style
(`Mapped[...]` + `mapped_column(...)`).

You should implement here:
- Task class inheriting from Base, table name "tasks"
- Fields:
    id (UUID, primary key)
    title (str, required)
    description (str, optional)
    status (enum: pending / in_progress / completed)  -> default "pending"
    priority (enum: low / medium / high / urgent)     -> default "medium"
    department (str)
    user_id (UUID, FK to users.id)  -> the OWNER of the task
    created_at (datetime), updated_at (datetime)

Every task belongs to exactly one user (`user_id`). A user must NEVER be able
to read, update or delete a task owned by another user.

After creating the model, remember to:
1. Import it in app/models/__init__.py (so Alembic can detect it)
2. Generate and apply a migration:
       alembic revision --autogenerate -m "create users and tasks tables"
       alembic upgrade head
"""
import uuid 
import enum
from datetime import datetime

from sqlalchemy import DateTime, String, Enum, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base

class StatusEnum(str, enum.Enum): 
    """Enum com os valores de Status da tarefa que vão ser escolhidos pelo usuário e salvo no banco de dados"""
    PENDING = "pending" 
    IN_PROGRESS = "in_progress" 
    COMPLETED = "completed"  

class PriorityEnum(str, enum.Enum): 
    """Enum com os valores de prioridade que vão ser escolhidos pelo usuário e salvo no banco de dados"""
    
    LOW = "low" 
    MEDIUM = "medium" 
    HIGH = "high" 
    URGENT = "urgent"

class Task(Base):  
    """Esta classe armazena as tarefas criadas pelo usuário"""

    __tablename__ = "tasks" 

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)  
    title: Mapped[str] = mapped_column(String(255), nullable=False)   
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)   
    status: Mapped[StatusEnum] = mapped_column(
        Enum(StatusEnum, name="status"),
        default=StatusEnum.PENDING,
        nullable=False,
    ) 
    priority: Mapped[PriorityEnum] = mapped_column( 
        Enum(PriorityEnum, name="priority"), 
        default=PriorityEnum.MEDIUM, 
        nullable=False,
    ) 
    department: Mapped[str] = mapped_column(String(100), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
