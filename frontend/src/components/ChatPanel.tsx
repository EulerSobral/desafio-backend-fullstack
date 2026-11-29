import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from 'react'
import { sendChatMessage } from '../api/chat'
import { ApiError } from '../api/client'
import type { Task } from '../types'

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  createdTask?: Task | null
}

interface ChatPanelProps {
  onTaskCreated: (task: Task) => void
  onUnauthorized?: () => void
  externalMessages?: ChatMessage[]
}

export default function ChatPanel({
  onTaskCreated,
  onUnauthorized,
  externalMessages = [],
}: ChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const historyRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    if (externalMessages.length > 0) {
      setMessages((prev) => [...prev, ...externalMessages])
    }
  }, [externalMessages])

  useEffect(() => {
    if (historyRef.current) {
      historyRef.current.scrollTop = historyRef.current.scrollHeight
    }
  }, [messages, loading])

  async function submitMessage(rawText: string) {
    const text = rawText.trim()
    if (!text || loading) return

    setInput('')
    setError(null)
    setMessages((prev) => [...prev, { role: 'user', content: text }])
    setLoading(true)

    try {
      const response = await sendChatMessage(text)
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: response.reply,
          createdTask: response.created_task,
        },
      ])
      if (response.created_task) {
        onTaskCreated(response.created_task)
      }
    } catch (err) {
      if (err instanceof ApiError && err.status === 401 && onUnauthorized) {
        onUnauthorized()
        return
      }
      setError(
        err instanceof Error
          ? err.message
          : 'Não foi possível contatar o assistente de IA no momento.',
      )
    } finally {
      setLoading(false)
    }
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    await submitMessage(input)
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      void submitMessage(input)
    }
  }

  return (
    <aside className="card stack">
      <h2>Assistente IA</h2>
      <p className="muted" style={{ margin: 0 }}>
        Ex.: “Cadastre uma tarefa urgente chamada ‘Revisar relatório financeiro’ para o
        departamento Comercial”
      </p>

      <div ref={historyRef} className="chat-history stack">
        {messages.length === 0 ? (
          <p className="muted">Nenhuma mensagem enviada ainda.</p>
        ) : (
          messages.map((msg, idx) => (
            <div key={idx} className={`chat-bubble chat-${msg.role}`}>
              <div>
                <strong>{msg.role === 'user' ? 'Você' : 'IA'}:</strong> {msg.content}
              </div>
              {msg.createdTask && (
                <div className="chat-created-task">
                  Tarefa criada: <strong>{msg.createdTask.title}</strong> (
                  {msg.createdTask.department} · {msg.createdTask.priority})
                </div>
              )}
            </div>
          ))
        )}
        {loading && <p className="muted">Pensando...</p>}
      </div>

      {error && <p className="error">{error}</p>}

      <form onSubmit={handleSubmit} className="stack">
        <textarea
          rows={3}
          maxLength={2000}
          placeholder="Digite um comando para o assistente... (Enter para enviar)"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={loading}
          required
        />
        <button type="submit" disabled={loading || !input.trim()}>
          {loading ? 'Enviando...' : 'Enviar'}
        </button>
      </form>
    </aside>
  )
}
