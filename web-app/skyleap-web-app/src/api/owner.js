export async function getExperienceHistory(signal) {
  const ownerId = import.meta.env.VITE_OWNER_ID
  const baseUrl = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '')
  if (!ownerId) throw new Error('Owner is not configured')

  const response = await fetch(`${baseUrl}/owner/${encodeURIComponent(ownerId)}`, { signal })
  if (!response.ok) throw new Error('Could not load experience')
  const owner = await response.json()
  const history = owner.profile?.experience_history
  if (!Array.isArray(history)) throw new Error('Invalid experience response')
  return history
}

export function formatMonth(value) {
  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
  const [year, month] = value.split('-')
  return `${months[Number(month) - 1]} ${year}`
}
