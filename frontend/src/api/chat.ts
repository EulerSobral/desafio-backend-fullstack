import type { ChatResponse } from '../types'
import { apiFetch } from './client'

export async function sendChatMessage(message: string): Promise<ChatResponse> {
  return apiFetch<ChatResponse>('/v1/chat', {
    method: 'POST',
    body: JSON.stringify({ message }),
  })
}
