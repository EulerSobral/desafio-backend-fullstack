import { useState, type FormEvent } from 'react'
import { createTask } from '../api/tasks'
import type { Task, TaskPriority } from '../types'

interface TaskFormProps {
  onCreated: (task: Task) => void
}

export default function TaskForm({ onCreated }: TaskFormProps) {
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [priority, setPriority] = useState<TaskPriority>('medium')
  const [department, setDepartment] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setLoading(true)

    try {
      const created = await createTask({
        title: title.trim(),
        description: description.trim() ? description.trim() : null,
        priority,
        department: department.trim(),
      })
      onCreated(created)
      setTitle('')
      setDescription('')
      setPriority('medium')
      setDepartment('')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao criar tarefa.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="card">
      <h2>Nova tarefa</h2>
      <form onSubmit={handleSubmit} className="stack">
        <input
          type="text"
          placeholder="Título da tarefa (mín. 3 caracteres)"
          minLength={3}
          maxLength={200}
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          disabled={loading}
          required
        />
        <textarea
          placeholder="Descrição (opcional)"
          rows={2}
          maxLength={255}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          disabled={loading}
        />
        <div className="row wrap">
          <label className="field-inline">
            <span>Prioridade:</span>
            <select
              value={priority}
              onChange={(e) => setPriority(e.target.value as TaskPriority)}
              disabled={loading}
            >
              <option value="low">Baixa</option>
              <option value="medium">Média</option>
              <option value="high">Alta</option>
              <option value="urgent">Urgente</option>
            </select>
          </label>
          <input
            type="text"
            placeholder="Departamento (ex.: Comercial, TI)"
            value={department}
            onChange={(e) => setDepartment(e.target.value)}
            disabled={loading}
            style={{ flex: 1 }}
            required
          />
        </div>
        {error && <p className="error">{error}</p>}
        <button type="submit" disabled={loading}>
          {loading ? 'Criando...' : 'Criar tarefa'}
        </button>
      </form>
    </section>
  )
}
