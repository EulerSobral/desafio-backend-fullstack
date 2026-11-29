import { useCallback, useEffect, useState } from 'react'
import { getMe } from '../api/auth'
import { ApiError } from '../api/client'
import { listTasks } from '../api/tasks'
import ChatPanel, { type ChatMessage } from '../components/ChatPanel'
import TaskAssistantPanel from '../components/TaskAssistantPanel'
import TaskForm from '../components/TaskForm'
import TaskList from '../components/TaskList'
import type { Task, TaskPriority, TaskStatus, User } from '../types'

interface TasksPageProps {
  onLogout: () => void
}

export default function TasksPage({ onLogout }: TasksPageProps) {
  const [user, setUser] = useState<User | null>(null)
  const [tasks, setTasks] = useState<Task[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [statusFilter, setStatusFilter] = useState<TaskStatus | ''>('')
  const [priorityFilter, setPriorityFilter] = useState<TaskPriority | ''>('')
  const [assistedTask, setAssistedTask] = useState<Task | null>(null)
  const [externalChatMessages, setExternalChatMessages] = useState<ChatMessage[]>([])

  const handleChatNotify = useCallback((userPrompt: string, assistantReply: string) => {
    setExternalChatMessages([
      { role: 'user', content: userPrompt },
      { role: 'assistant', content: assistantReply },
    ])
  }, [])

  const handleApiError = useCallback(
    (err: unknown, fallbackMessage: string) => {
      if (err instanceof ApiError && err.status === 401) {
        onLogout()
        return
      }
      setError(err instanceof Error ? err.message : fallbackMessage)
    },
    [onLogout],
  )

  const fetchTasks = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const items = await listTasks({
        status: statusFilter || undefined,
        priority: priorityFilter || undefined,
      })
      setTasks(items)
    } catch (err) {
      handleApiError(err, 'Erro ao carregar tarefas.')
    } finally {
      setLoading(false)
    }
  }, [statusFilter, priorityFilter, handleApiError])

  useEffect(() => {
    getMe()
      .then(setUser)
      .catch((err) => handleApiError(err, 'Erro ao carregar dados do usuário.'))
  }, [handleApiError])

  useEffect(() => {
    void fetchTasks()
  }, [fetchTasks])

  return (
    <main className="container">
      <header className="row between wrap">
        <div>
          <h1 style={{ marginBottom: '0.25rem' }}>Minhas tarefas</h1>
          {user && (
            <p className="muted" style={{ margin: 0 }}>
              Olá, <strong>{user.full_name}</strong> ({user.email})
            </p>
          )}
        </div>
        <button onClick={onLogout} className="btn-secondary">
          Sair
        </button>
      </header>

      {error && <p className="error">{error}</p>}

      <div className="grid">
        <section className="stack">
          <TaskForm onCreated={() => void fetchTasks()} />
          <TaskList
            tasks={tasks}
            loading={loading}
            statusFilter={statusFilter}
            priorityFilter={priorityFilter}
            onStatusFilterChange={setStatusFilter}
            onPriorityFilterChange={setPriorityFilter}
            onChanged={() => void fetchTasks()}
            onAssist={(task) => setAssistedTask(task)}
          />
        </section>

        <ChatPanel
          onTaskCreated={(createdTask) => {
            setTasks((prev) =>
              prev.some((t) => t.id === createdTask.id)
                ? prev
                : [createdTask, ...prev],
            )
            void fetchTasks()
          }}
          onUnauthorized={onLogout}
          externalMessages={externalChatMessages}
        />
      </div>

      {assistedTask && (
        <TaskAssistantPanel
          task={assistedTask}
          onClose={() => setAssistedTask(null)}
          onChatNotify={handleChatNotify}
        />
      )}
    </main>
  )
}
