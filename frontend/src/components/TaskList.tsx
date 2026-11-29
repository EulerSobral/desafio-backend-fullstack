import { useState } from 'react'
import { deleteTask, updateTask } from '../api/tasks'
import type { Task, TaskPriority, TaskStatus } from '../types'

interface TaskListProps {
  tasks: Task[]
  loading?: boolean
  statusFilter: TaskStatus | ''
  priorityFilter: TaskPriority | ''
  onStatusFilterChange: (status: TaskStatus | '') => void
  onPriorityFilterChange: (priority: TaskPriority | '') => void
  onChanged: () => void
  onAssist: (task: Task) => void
}

const PRIORITY_LABELS: Record<TaskPriority, string> = {
  low: 'Baixa',
  medium: 'Média',
  high: 'Alta',
  urgent: 'Urgente',
}

const STATUS_LABELS: Record<TaskStatus, string> = {
  pending: 'Pendente',
  in_progress: 'Em andamento',
  completed: 'Concluída',
}

export default function TaskList({
  tasks,
  loading = false,
  statusFilter,
  priorityFilter,
  onStatusFilterChange,
  onPriorityFilterChange,
  onChanged,
  onAssist,
}: TaskListProps) {
  const [busyTaskId, setBusyTaskId] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)

  async function handleStatusChange(taskId: string, newStatus: TaskStatus) {
    setBusyTaskId(taskId)
    setActionError(null)
    try {
      await updateTask(taskId, { status: newStatus })
      onChanged()
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Erro ao atualizar tarefa.')
    } finally {
      setBusyTaskId(null)
    }
  }

  async function handleDelete(taskId: string) {
    setBusyTaskId(taskId)
    setActionError(null)
    try {
      await deleteTask(taskId)
      onChanged()
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Erro ao excluir tarefa.')
    } finally {
      setBusyTaskId(null)
    }
  }

  return (
    <section className="card stack">
      <div className="row between wrap">
        <h2 style={{ margin: 0 }}>Tarefas ({tasks.length})</h2>
        <div className="row wrap">
          <select
            aria-label="Filtrar por status"
            value={statusFilter}
            onChange={(e) => onStatusFilterChange(e.target.value as TaskStatus | '')}
          >
            <option value="">Todos os status</option>
            <option value="pending">{STATUS_LABELS.pending}</option>
            <option value="in_progress">{STATUS_LABELS.in_progress}</option>
            <option value="completed">{STATUS_LABELS.completed}</option>
          </select>

          <select
            aria-label="Filtrar por prioridade"
            value={priorityFilter}
            onChange={(e) => onPriorityFilterChange(e.target.value as TaskPriority | '')}
          >
            <option value="">Todas as prioridades</option>
            <option value="low">{PRIORITY_LABELS.low}</option>
            <option value="medium">{PRIORITY_LABELS.medium}</option>
            <option value="high">{PRIORITY_LABELS.high}</option>
            <option value="urgent">{PRIORITY_LABELS.urgent}</option>
          </select>
        </div>
      </div>

      {actionError && <p className="error">{actionError}</p>}

      {loading ? (
        <p className="muted">Carregando tarefas...</p>
      ) : tasks.length === 0 ? (
        <p className="muted">Nenhuma tarefa encontrada.</p>
      ) : (
        <ul className="task-list">
          {tasks.map((task) => {
            const isBusy = busyTaskId === task.id
            return (
              <li key={task.id} className="task-item">
                <div className="task-header row between wrap">
                  <div className="row wrap">
                    <strong className={task.status === 'completed' ? 'task-done' : ''}>
                      {task.title}
                    </strong>
                    <span className={`badge priority-${task.priority}`}>
                      {PRIORITY_LABELS[task.priority]}
                    </span>
                    <span className="badge badge-dept">{task.department}</span>
                  </div>

                  <div className="row wrap">
                    <select
                      aria-label={`Status de ${task.title}`}
                      value={task.status}
                      disabled={isBusy}
                      onChange={(e) =>
                        handleStatusChange(task.id, e.target.value as TaskStatus)
                      }
                    >
                      <option value="pending">{STATUS_LABELS.pending}</option>
                      <option value="in_progress">{STATUS_LABELS.in_progress}</option>
                      <option value="completed">{STATUS_LABELS.completed}</option>
                    </select>

                    <button
                      type="button"
                      className="btn-secondary"
                      onClick={() => onAssist(task)}
                      disabled={isBusy}
                    >
                      Pedir ajuda à IA
                    </button>

                    <button
                      type="button"
                      className="btn-danger"
                      onClick={() => handleDelete(task.id)}
                      disabled={isBusy}
                    >
                      Excluir
                    </button>
                  </div>
                </div>

                {task.description && (
                  <p className="task-description muted">{task.description}</p>
                )}
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}
