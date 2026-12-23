import { requestJson } from '../../../shared/lib/http.js'

function apiSection(section) {
  return section === 'general' ? 'hero' : section
}

function sectionPath(section) {
  return '/admin/portfolio/' + apiSection(section)
}

export async function getSection(section, signal) {
  try {
    const { data, headers } = await requestJson(sectionPath(section), { signal })
    const version = headers.get('ETag')
    if (!version) throw new Error('Missing section version')
    return { data, version }
  } catch (error) {
    if (error.status === 404) {
      const name = apiSection(section)
      const expectedDetail = name[0].toUpperCase() + name.slice(1) + ' not found'
      const body = await error.response.json()
      if (body.detail === expectedDetail) return { data: null, version: null }
    }
    throw error
  }
}

export async function saveSection(section, data, version) {
  const precondition = version === null ? { 'If-None-Match': '*' } : { 'If-Match': version }
  const result = await requestJson(sectionPath(section), {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json', ...precondition },
    body: data,
  })
  return result.data
}
