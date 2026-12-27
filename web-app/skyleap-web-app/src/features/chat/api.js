import { getAuthHeaders } from '../auth/session.js'
import { getJson, requestJson } from '../../shared/lib/http.js'

export async function getMessages(signal) {
  const path = '/contact/messages'
  return getJson(path, { signal, headers: await getAuthHeaders(path) })
}

export async function sendMessage(message) {
  const path = '/contact/messages'
  const { data } = await requestJson(path, {
    method: 'POST',
    headers: { ...await getAuthHeaders(path), 'Content-Type': 'application/json' },
    body: { message },
  })
  return data
}

export async function getAdminMessages(userId, signal) {
  const path = '/admin/contact/messages/' + encodeURIComponent(userId)
  return getJson(path, { signal, headers: await getAuthHeaders(path, true) })
}
