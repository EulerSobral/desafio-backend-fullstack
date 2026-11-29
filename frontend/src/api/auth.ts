import type { RegisterRequest, TokenResponse, User } from '../types'
import { apiFetch, tokenStorage } from './client'

export async function login(email: string, password: string): Promise<void> {
  const response = await apiFetch<TokenResponse>('/v1/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
  tokenStorage.set(response.access_token)
}

export async function register(data: RegisterRequest): Promise<User> {
  return apiFetch<User>('/v1/auth/register', {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

export async function getMe(): Promise<User> {
  return apiFetch<User>('/v1/auth/me')
}

export function logout(): void {
  tokenStorage.clear()
}

export function isAuthenticated(): boolean {
  return tokenStorage.get() !== null
}
