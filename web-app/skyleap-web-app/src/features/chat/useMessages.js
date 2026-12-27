import { useEffect, useState } from 'react'
import { getAdminMessages, getMessages, sendMessage } from './api.js'

function toMessage(row, admin) {
  return {
    id: row.message_id,
    sentAt: row.sent_at,
    text: row.message,
    outgoing: row.sender === (admin ? 'ADMIN' : 'USER'),
  }
}

export function useMessages(userId, admin = false) {
  const [attempt, setAttempt] = useState(0)
  const [result, setResult] = useState(null)

  useEffect(() => {
    if (!userId) return
    const controller = new AbortController()
    const { signal } = controller

    async function load() {
      try {
        const rows = admin ? await getAdminMessages(userId, signal) : await getMessages(signal)
        if (signal.aborted) return
        const messages = rows.map((row) => toMessage(row, admin))
        setResult({ userId, admin, attempt, messages })
      } catch (error) {
        if (signal.aborted) return
        const message = error.status === 401 ? 'Your session expired. Sign in again.'
          : error.status === 403 ? 'You do not have access to this conversation.'
          : 'Could not load messages.'
        setResult({ userId, admin, attempt, messages: [], error: message })
      }
    }

    load()
    return () => controller.abort()
  }, [userId, admin, attempt])

  const current = result?.userId === userId && result?.admin === admin && result?.attempt === attempt

  async function send(text, userName) {
    const message = toMessage(await sendMessage(text, userName), false)
    setResult((previous) => {
      if (previous?.userId !== userId || previous.admin || previous.attempt !== attempt) return previous
      return { ...previous, messages: [...previous.messages, message] }
    })
  }

  return {
    onSend: !admin && userId ? send : undefined,
    messages: current ? result.messages : [],
    loading: Boolean(userId) && !current,
    error: current ? result.error : null,
    retry: () => setAttempt((value) => value + 1),
  }
}
