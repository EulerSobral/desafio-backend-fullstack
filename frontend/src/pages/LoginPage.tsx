import { useState, type FormEvent } from 'react'
import { login, register } from '../api/auth'
import { ApiError } from '../api/client'

interface LoginPageProps {
  onLogin: () => void
}

export default function LoginPage({ onLogin }: LoginPageProps) {
  const [isRegisterMode, setIsRegisterMode] = useState(false)
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setLoading(true)

    try {
      if (isRegisterMode) {
        await register({ email, full_name: fullName, password })
      }
      await login(email, password)
      onLogin()
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.status === 401) {
          setError(err.message || 'E-mail ou senha inválidos.')
        } else {
          setError(err.message)
        }
      } else {
        setError(err instanceof Error ? err.message : 'Erro inesperado ao autenticar.')
      }
    } finally {
      setLoading(false)
    }
  }

  function toggleMode() {
    setIsRegisterMode((prev) => !prev)
    setError(null)
  }

  return (
    <main className="container narrow">
      <div className="card stack">
        <h1>{isRegisterMode ? 'Criar conta' : 'Entrar'}</h1>
        <form onSubmit={handleSubmit} className="stack">
          {isRegisterMode && (
            <input
              type="text"
              placeholder="Nome completo"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              disabled={loading}
              required
            />
          )}
          <input
            type="email"
            placeholder="E-mail"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            disabled={loading}
            required
          />
          <input
            type="password"
            placeholder={isRegisterMode ? 'Senha (mín. 8 caracteres)' : 'Senha'}
            minLength={isRegisterMode ? 8 : undefined}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            disabled={loading}
            required
          />
          {error && <p className="error">{error}</p>}
          <button type="submit" disabled={loading}>
            {loading
              ? isRegisterMode
                ? 'Cadastrando...'
                : 'Entrando...'
              : isRegisterMode
                ? 'Cadastrar e Entrar'
                : 'Entrar'}
          </button>
        </form>

        <button
          type="button"
          className="btn-secondary"
          onClick={toggleMode}
          disabled={loading}
        >
          {isRegisterMode
            ? 'Já tem uma conta? Faça login'
            : 'Não tem conta? Cadastre-se'}
        </button>
      </div>
    </main>
  )
}
