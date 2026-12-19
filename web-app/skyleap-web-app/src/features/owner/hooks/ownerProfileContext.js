import { createContext } from 'react'

// null means "no provider above": useOwnerProfile turns that into an error.
// Inside the provider the value is { status: 'loading' | 'ready' | 'error', profile }.
export const OwnerProfileContext = createContext(null)
