import { useEffect, useRef, useState } from 'react'
import { getAdminMessages, getMessages, sendAdminReply, sendMessage } from './api.js'

function toMessage(row, admin) {
  return {
    id: row.message_id,
    sentAt: row.sent_at,
    text: row.message,
    outgoing: row.sender === (admin ? 'ADMIN' : 'USER'),
  }
}

// A history request can finish after a successful send. Keep both sets of saved messages.
function mergeMessages(previous, incoming) {
  const ids = new Set(previous.map((message) => message.id))
  const added = incoming.filter((message) => !ids.has(message.id))
  if (!added.length) return previous
  return [...previous, ...added].sort((a, b) => Date.parse(a.sentAt) - Date.parse(b.sentAt))
}

export function useMessages(userId, { admin = false, poll = false } = {}) {
  const [result, setResult] = useState(null)
  const [refreshing, setRefreshing] = useState(false)
  const refresh = useRef(null)

  useEffect(() => {
    if (!userId) return
    const controller = new AbortController()
    const { signal } = controller
    let active = false
    let timer

    function schedule() {
      if (poll && !document.hidden && !signal.aborted) timer = setTimeout(load, 10_000)
    }

    async function load() {
      if (active || signal.aborted) return
      clearTimeout(timer)
      active = true
      setRefreshing(true)
      try {
        const rows = admin ? await getAdminMessages(userId, signal) : await getMessages(signal)
        if (signal.aborted) return
        const messages = rows.map((row) => toMessage(row, admin))
        setResult((previous) => ({
          userId, admin,
          messages: previous?.userId === userId && previous.admin === admin
            ? mergeMessages(previous.messages, messages) : messages,
        }))
      } catch (error) {
        if (signal.aborted) return
        const message = error.status === 401 ? 'Your session expired. Sign in again.'
          : error.status === 403 ? 'You do not have access to this conversation.'
          : 'Could not load messages.'
        setResult((previous) => {
          if (previous?.userId === userId && previous.admin === admin && !previous.error &&
              error.status !== 401 && error.status !== 403) {
            return { ...previous, refreshError: 'Could not refresh messages.' }
          }
          return { userId, admin, messages: [], error: message }
        })
      } finally {
        active = false
        if (!signal.aborted) {
          setRefreshing(false)
          schedule()
        }
      }
    }

    function handleVisibility() {
      if (document.hidden) clearTimeout(timer)
      else load()
    }

    refresh.current = load
    if (poll) document.addEventListener('visibilitychange', handleVisibility)
    if (!poll || !document.hidden) load()
    return () => {
      refresh.current = null
      clearTimeout(timer)
      document.removeEventListener('visibilitychange', handleVisibility)
      controller.abort()
    }
  }, [userId, admin, poll])

  const current = result?.userId === userId && result?.admin === admin

  async function send(text, userName) {
    const row = admin
      ? await sendAdminReply(userId, text, result.messages.at(-1).sentAt)
      : await sendMessage(text, userName)
    const message = toMessage(row, admin)
    setResult((previous) => {
      if (previous?.userId !== userId || previous.admin !== admin) return previous
      return { ...previous, messages: mergeMessages(previous.messages, [message]) }
    })
    return row
  }

  return {
    onSend: userId ? send : undefined,
    messages: current ? result.messages : [],
    loading: Boolean(userId) && !current,
    error: current ? result.error : null,
    refreshError: current ? result.refreshError : null,
    refreshing,
    retry: userId ? () => refresh.current?.() : undefined,
  }
}
