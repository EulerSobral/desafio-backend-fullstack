import { useCallback, useEffect, useState } from 'react'
import { sendChatMessage } from '../api/chat'
import { getTaskAssistance } from '../api/tasks'
import type { Task, TaskAssistance } from '../types'

interface TaskAssistantPanelProps {
  task: Task
  onClose: () => void
  onChatNotify?: (userPrompt: string, assistantReply: string) => void
}

function formatAssistanceForChat(task: Task, data: TaskAssistance): string {
  const stepsText = data.steps.map((s, i) => `${i + 1}. ${s}`).join('\n')
  const questionsText =
    data.clarifying_questions.length > 0
      ? `\nPerguntas: ${data.clarifying_questions.join(' | ')}`
      : ''
  return `Plano para "${task.title}" (${data.complexity}, ~${data.estimated_hours}h):\n${data.summary}\nPassos:\n${stepsText}${questionsText}`
}

export default function TaskAssistantPanel({
  task,
  onClose,
  onChatNotify,
}: TaskAssistantPanelProps) {
  const [assistance, setAssistance] = useState<TaskAssistance | null>(null)
  const [chatFallbackReply, setChatFallbackReply] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetchAssistance = useCallback(async () => {
    setLoading(true)
    setError(null)
    setChatFallbackReply(null)
    const userPrompt = `Me ajude a executar a tarefa "${task.title}" (Departamento: ${task.department}, Prioridade: ${task.priority}${task.description ? `, Descrição: ${task.description}` : ''}). Avalie a complexidade e monte um plano de execução passo a passo.`

    try {
      const data = await getTaskAssistance(task.id)
      setAssistance(data)
      onChatNotify?.(userPrompt, formatAssistanceForChat(task, data))
    } catch {
      try {
        const chatRes = await sendChatMessage(userPrompt)
        setChatFallbackReply(chatRes.reply)
        onChatNotify?.(userPrompt, chatRes.reply)
      } catch (chatErr) {
        setError(
          chatErr instanceof Error
            ? chatErr.message
            : 'Não foi possível gerar a análise da IA no momento.',
        )
      }
    } finally {
      setLoading(false)
    }
  }, [task, onChatNotify])

  useEffect(() => {
    void fetchAssistance()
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

      {!loading && !error && chatFallbackReply && (
        <div className="stack">
          <p style={{ margin: 0, whiteSpace: 'pre-wrap' }}>{chatFallbackReply}</p>
        </div>
      )}

      {!loading && !error && assistance && (
        <div className="stack">
          <p style={{ margin: 0 }}>
            <strong>Resumo:</strong> {assistance.summary}
          </p>
          <div className="row wrap">
            <span className="badge">Complexidade: {assistance.complexity}</span>
            <span className="badge">Esforço estimado: {assistance.estimated_hours}h</span>
            <span className={`badge priority-${assistance.suggested_priority}`}>
              Prioridade sugerida: {assistance.suggested_priority}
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
