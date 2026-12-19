import { useEffect, useState } from 'react'
import { getOwnerProfile, OwnerProfileContext } from '../features/owner/index.js'

/** Fetches the owner profile once and shares it with every page through context. */
export default function OwnerProfileProvider({ children }) {
  const [state, setState] = useState({ status: 'loading', profile: null })

  useEffect(() => {
    const controller = new AbortController()
    getOwnerProfile(controller.signal)
      .then((profile) => {
        if (!controller.signal.aborted) setState({ status: 'ready', profile })
      })
      .catch((error) => {
        if (controller.signal.aborted) return
        console.error('Could not load the owner profile:', error)
        setState({ status: 'error', profile: null })
      })
    // StrictMode mounts twice in development: aborting here cancels the first request.
    return () => controller.abort()
  }, [])

  return <OwnerProfileContext value={state}>{children}</OwnerProfileContext>
}
