import { useEffect, useState } from 'react'
import { displayName } from '../auth/session.js'
import { getConversations } from './api.js'

function toConversation(row) {
  const name = displayName(row.user_name, row.user_id) || 'Unknown visitor'
  const words = name.split(/\s+/)
  const initials = words.length > 1 ? words[0][0] + words.at(-1)[0] : name.slice(0, 2)
  return {
    id: row.user_id,
    name,
    initials: initials.toUpperCase(),
    snippet: (row.last_sender === 'ADMIN' ? 'You: ' : '') + row.last_message,
    sentAt: row.last_message_at,
    unread: row.unread_count,
  }
}

function mergePage(previous, rows) {
  const byId = new Map(previous.map((item) => [item.id, item]))
  for (const row of rows) {
    const existing = byId.get(row.user_id)
    if (!existing || Date.parse(row.last_message_at) >= Date.parse(existing.sentAt)) {
      byId.set(row.user_id, toConversation(row))
    }
  }
  return [...byId.values()].sort((a, b) => Date.parse(b.sentAt) - Date.parse(a.sentAt))
}

export function useConversations() {
  const [request, setRequest] = useState({ cursor: null })
  const [page, setPage] = useState({ conversations: [], cursor: null })

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller
    async function load() {
      try {
        const data = await getConversations(request.cursor, signal)
        if (signal.aborted) return
        setPage((previous) => ({
          request,
          conversations: mergePage(request.cursor ? previous.conversations : [], data.conversations),
          cursor: data.next_cursor,
        }))
      } catch (error) {
        if (signal.aborted) return
        const message = error.status === 401 ? 'Session expired. Sign in again.'
          : error.status === 403 ? 'Administrator access required.'
          : 'Could not load conversations.'
        setPage((previous) => ({ ...previous, request, error: message }))
      }
    }
    load()
    return () => controller.abort()
  }, [request])

  const loading = page.request !== request
  const unreadCount = page.conversations.filter(({ unread }) => unread > 0).length

  function recordReply(reply) {
    setPage((previous) => {
      const conversation = previous.conversations.find(({ id }) => id === reply.user_id)
      if (!conversation || Date.parse(conversation.sentAt) > Date.parse(reply.sent_at)) return previous
      const updated = {
        ...conversation,
        snippet: 'You: ' + reply.message,
        sentAt: reply.sent_at,
        unread: 0,
      }
      return {
        ...previous,
        conversations: [updated, ...previous.conversations.filter(({ id }) => id !== reply.user_id)],
      }
    })
  }

  return {
    recordReply,
    conversations: page.conversations,
    unreadCount,
    unreadLabel: page.cursor ? unreadCount + '+' : String(unreadCount),
    loading,
    error: loading ? null : page.error,
    hasMore: Boolean(page.cursor),
    loadMore: () => setRequest({ cursor: page.cursor }),
    refresh: () => setRequest({ cursor: null }),
    retry: () => setRequest({ cursor: request.cursor }),
  }
}
