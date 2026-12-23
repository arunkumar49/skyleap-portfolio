import { getJson } from '../../../shared/lib/http.js'
import { mapPortfolioSection } from '../model/ownerProfile.js'

export async function getPortfolioSection(section, signal) {
  try {
    const data = await getJson('/portfolio/' + section, { signal })
    return { status: 'ready', data: mapPortfolioSection(section, data) }
  } catch (error) {
    if (error.status === 404) {
      const label = section[0].toUpperCase() + section.slice(1)
      const body = await error.response.json()
      if (body.detail === label + ' not found') return { status: 'missing' }
    }
    throw error
  }
}
