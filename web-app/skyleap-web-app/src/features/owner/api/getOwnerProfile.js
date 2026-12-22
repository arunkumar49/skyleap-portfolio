import { getJson } from '../../../shared/lib/http.js'
import { toOwnerProfile } from '../model/ownerProfile.js'

export async function getOwnerProfile(signal) {
  const json = await getJson('/portfolio', { signal })
  return toOwnerProfile(json)
}
