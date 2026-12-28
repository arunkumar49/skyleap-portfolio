import { getAuthHeaders } from '../auth/session.js'
import { getJson, requestJson } from '../../shared/lib/http.js'

export async function getMessages(signal) {
  const path = '/contact/messages'
  return getJson(path, { signal, headers: await getAuthHeaders(path) })
}

export async function getDisplayName(signal) {
  const path = '/contact/display-name'
  const data = await getJson(path, { signal, headers: await getAuthHeaders(path) })
  return data.user_name
}

export async function sendMessage(message, userName) {
  const path = '/contact/messages'
  const { data } = await requestJson(path, {
    method: 'POST',
    headers: { ...await getAuthHeaders(path), 'Content-Type': 'application/json' },
    body: { message, user_name: userName },
  })
  return data
}

export async function getConversations(cursor, signal) {
  const path = '/admin/contact/conversations'
  const params = new URLSearchParams({ limit: '10' })
  if (cursor) params.set('cursor', cursor)
  return getJson(path + '?' + params, { signal, headers: await getAuthHeaders(path, true) })
}

export async function getAdminMessages(userId, signal) {
  const path = '/admin/contact/messages/' + encodeURIComponent(userId)
  return getJson(path, { signal, headers: await getAuthHeaders(path, true) })
}

export async function sendAdminReply(userId, message, lastSeenAt) {
  const path = '/admin/contact/messages/' + encodeURIComponent(userId)
  const params = new URLSearchParams({ last_seen_at: lastSeenAt })
  const { data } = await requestJson(path + '?' + params, {
    method: 'POST',
    headers: { ...await getAuthHeaders(path, true), 'Content-Type': 'application/json' },
    body: { message },
  })
  return data
}
