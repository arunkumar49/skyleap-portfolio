import { apiBaseUrl } from '../config/env.js'

export class HttpError extends Error {
  constructor(status, path, method = 'GET') {
    super(`${method} ${path} failed with status ${status}`)
    this.name = 'HttpError'
    this.status = status
  }
}

export async function requestJson(path, { signal, method = 'GET', body, headers } = {}) {
  const response = await fetch(`${apiBaseUrl}${path}`, {
    method,
    signal,
    headers: { Accept: 'application/json', ...headers },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!response.ok) {
    const error = new HttpError(response.status, path, method)
    error.response = response
    throw error
  }
  return { data: await response.json(), headers: response.headers }
}

export async function getJson(path, options) {
  const { data } = await requestJson(path, options)
  return data
}
