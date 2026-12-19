import { ownerId } from '../../../shared/config/env.js'
import { getJson } from '../../../shared/lib/http.js'
import { toOwnerProfile } from '../model/ownerProfile.js'

export async function getOwnerProfile(signal) {
  if (!ownerId) throw new Error('VITE_OWNER_ID is not set')
  const json = await getJson(`/owner/${encodeURIComponent(ownerId)}`, { signal })
  return toOwnerProfile(json)
}
