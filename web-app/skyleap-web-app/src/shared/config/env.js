/*
 * Build-time configuration. Vite exposes only VITE_-prefixed variables to the
 * browser and inlines them into the public bundle, so never put secrets here.
 */

export const ownerId = import.meta.env.VITE_OWNER_ID ?? ''

// Empty means same-origin requests.
export const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '')
