import { useState, type FormEvent } from 'react'
import { sendChatMessage } from '../api/chat'
import type { Task } from '../types'

interface ChatPanelProps {
  onTaskCreated: (task: Task) => void
}

interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
}

export default function ChatPanel({ onTaskCreated }: ChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const text = input.trim()
    if (!text) return

    setInput('')
    setError(null)
    setMessages((prev) => [...prev, { role: 'user', content: text }])
    setLoading(true)

    try {
      const response = await sendChatMessage(text)
      setMessages((prev) => [...prev, { role: 'assistant', content: response.reply }])
      if (response.created_task) {
        onTaskCreated(response.created_task)
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Não foi possível contatar o assistente de IA no momento.',
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <aside className="card stack">
      <h2>Assistente IA</h2>
      <p className="muted" style={{ margin: 0 }}>
        Ex.: “Cadastre uma tarefa urgente chamada ‘Revisar relatório financeiro’ para o
        departamento Comercial”
      </p>

      <div className="chat-history stack">
        {messages.length === 0 ? (
          <p className="muted">Nenhuma mensagem enviada ainda.</p>
        ) : (
          messages.map((msg, idx) => (
            <div key={idx} className={`chat-bubble chat-${msg.role}`}>
              <strong>{msg.role === 'user' ? 'Você' : 'IA'}:</strong> {msg.content}
            </div>
          ))
        )}
        {loading && <p className="muted">Pensando...</p>}
      </div>

      {error && <p className="error">{error}</p>}

      <form onSubmit={handleSubmit} className="stack">
        <textarea
          rows={3}
          placeholder="Digite um comando para o assistente..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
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
