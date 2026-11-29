import { useCallback, useEffect, useState } from 'react'
import { ApiError } from '../api/client'
import { getTaskAssistance } from '../api/tasks'
import type { Task, TaskAssistance } from '../types'

interface TaskAssistantPanelProps {
  task: Task
  onClose: () => void
  onUnauthorized?: () => void
}

const COMPLEXITY_LABELS: Record<TaskAssistance['complexity'], string> = {
  low: 'Baixa',
  medium: 'Média',
  high: 'Alta',
}

const PRIORITY_LABELS: Record<Task['priority'], string> = {
  low: 'Baixa',
  medium: 'Média',
  high: 'Alta',
  urgent: 'Urgente',
}

export default function TaskAssistantPanel({
  task,
  onClose,
  onUnauthorized,
}: TaskAssistantPanelProps) {
  const [assistance, setAssistance] = useState<TaskAssistance | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetchAssistance = useCallback(
    async (signal?: AbortSignal) => {
      setLoading(true)
      setError(null)
      setAssistance(null)

      try {
        const data = await getTaskAssistance(task.id, signal)
        if (signal?.aborted) return
        setAssistance(data)
      } catch (err) {
        if (signal?.aborted || (err instanceof DOMException && err.name === 'AbortError')) {
          return
        }
        if (err instanceof ApiError && err.status === 401 && onUnauthorized) {
          onUnauthorized()
          return
        }
        setError(
          err instanceof Error
            ? err.message
            : 'Não foi possível gerar o plano de execução da IA no momento.',
        )
      } finally {
        if (!signal?.aborted) {
          setLoading(false)
        }
      }
    },
    [task.id, onUnauthorized],
  )

  useEffect(() => {
    const controller = new AbortController()
    void fetchAssistance(controller.signal)
    return () => controller.abort()
  }, [fetchAssistance])

  return (
    <section className="card stack" style={{ marginTop: '1rem' }}>
      <header className="row between wrap">
        <h2 style={{ margin: 0 }}>Ajuda da IA: {task.title}</h2>
        <div className="row">
          <button
            type="button"
            className="btn-secondary"
            onClick={() => void fetchAssistance()}
            disabled={loading}
          >
            Gerar novamente
          </button>
          <button type="button" onClick={onClose}>
            Fechar
          </button>
        </div>
      </header>

      {loading && <p className="muted">Avaliando tarefa e montando plano de execução...</p>}
      {error && <p className="error">{error}</p>}

      {!loading && !error && assistance && (
        <div className="stack">
          <p style={{ margin: 0 }}>
            <strong>Resumo:</strong> {assistance.summary}
          </p>
          <div className="row wrap">
            <span className="badge">
              Complexidade: {COMPLEXITY_LABELS[assistance.complexity] ?? assistance.complexity}
            </span>
            <span className="badge">Esforço estimado: {assistance.estimated_hours}h</span>
            <span className={`badge priority-${assistance.suggested_priority}`}>
              Prioridade sugerida:{' '}
              {PRIORITY_LABELS[assistance.suggested_priority] ?? assistance.suggested_priority}
            </span>
          </div>
          <p className="muted" style={{ margin: 0 }}>
            <strong>Justificativa da prioridade:</strong> {assistance.priority_reason}
          </p>

          {assistance.steps.length > 0 && (
            <div>
              <strong>Passos sugeridos:</strong>
              <ol>
                {assistance.steps.map((step, i) => (
                  <li key={i}>{step}</li>
                ))}
              </ol>
            </div>
          )}

          {assistance.risks.length > 0 && (
            <div>
              <strong>Riscos e pontos de atenção:</strong>
              <ul>
                {assistance.risks.map((risk, i) => (
                  <li key={i}>{risk}</li>
                ))}
              </ul>
            </div>
          )}

          {assistance.clarifying_questions.length > 0 && (
            <div>
              <strong>Perguntas de esclarecimento:</strong>
              <ul>
                {assistance.clarifying_questions.map((question, i) => (
                  <li key={i}>{question}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </section>
  )
}
