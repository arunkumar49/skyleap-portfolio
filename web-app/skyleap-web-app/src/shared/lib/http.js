import { apiBaseUrl } from '../config/env.js'

export class HttpError extends Error {
  constructor(status, path) {
    super(`GET ${path} failed with status ${status}`)
    this.name = 'HttpError'
    this.status = status
  }
}

/** GET a JSON resource from the API. Throws HttpError for any non-2xx response. */
export async function getJson(path, { signal } = {}) {
  const response = await fetch(`${apiBaseUrl}${path}`, {
    signal,
    headers: { Accept: 'application/json' },
  })
  if (!response.ok) throw new HttpError(response.status, path)
  return response.json()
}
