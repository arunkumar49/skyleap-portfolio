const signOutReturnKey = 'skyleap.signOutReturnPath'
const signOutReturnLifetime = 5 * 60 * 1000

export function getReturnPath(value, origin = window.location.origin) {
  if (typeof value !== 'string' || !value.startsWith('/') || value.startsWith('//')) return null

  let url
  try {
    url = new URL(value, origin)
  } catch {
    return null
  }
  if (url.origin !== origin || url.pathname.startsWith('//')) return null
  if (url.pathname.replace(/\/+$/, '').toLowerCase() === '/signin') return null

  return url.pathname + url.search + url.hash
}

export function saveSignOutReturnPath(value) {
  const path = getReturnPath(value)
  if (!path) return

  try {
    window.sessionStorage.setItem(signOutReturnKey, JSON.stringify({
      path,
      expiresAt: Date.now() + signOutReturnLifetime,
    }))
  } catch {
    // Sign-out can continue if browser storage is unavailable.
  }
}

export function takeSignOutReturnPath() {
  try {
    const saved = window.sessionStorage.getItem(signOutReturnKey)
    window.sessionStorage.removeItem(signOutReturnKey)
    const entry = JSON.parse(saved)
    if (!Number.isFinite(entry?.expiresAt) || entry.expiresAt <= Date.now()) return null
    return getReturnPath(entry.path)
  } catch {
    return null
  }
}
