import { getAuthHeaders } from '../auth/session.js'
import { getJson } from '../../shared/lib/http.js'

export async function getMessages(signal) {
  const path = '/contact/messages'
  return getJson(path, { signal, headers: await getAuthHeaders(path) })
}

export async function getAdminMessages(userId, signal) {
  const path = '/admin/contact/messages/' + encodeURIComponent(userId)
  return getJson(path, { signal, headers: await getAuthHeaders(path, true) })
}
