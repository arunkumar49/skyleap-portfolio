import { useContext } from 'react'
import { OwnerProfileContext } from './ownerProfileContext.js'

/**
 * The owner profile shared by every page: { status, profile }.
 * profile is null until status is 'ready'.
 */
export function useOwnerProfile() {
  const value = useContext(OwnerProfileContext)
  if (value === null) throw new Error('useOwnerProfile must be used inside <OwnerProfileProvider>')
  return value
}
