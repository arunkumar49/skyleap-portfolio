import { useEffect, useState } from 'react'
import { useLocation } from 'react-router'
import { getPortfolioSection, OwnerProfileContext } from '../features/owner/index.js'

const layoutSections = ['hero', 'contact', 'social']
const pageSections = {
  '/about': ['about', 'education', 'experience', 'skills', 'writing'],
  '/projects': ['projects', 'research'],
}

export default function OwnerProfileProvider({ children }) {
  const location = useLocation()
  const pathname = location.pathname.replace(/\/$/, '').toLowerCase()
  const [requests, setRequests] = useState({})
  const [state, setState] = useState({ key: null, results: {} })
  // A new navigation gets freshly loaded sections even if the URL was visited before.
  const sections = state.key === location.key ? state.results : {}

  useEffect(() => {
    const ids = [...layoutSections, ...(pageSections[pathname] ?? [])]
    const controllers = new Map()
    for (const id of ids) {
      const controller = new AbortController()
      controllers.set(id, controller)
      getPortfolioSection(id, controller.signal).then((result) => {
        if (!controller.signal.aborted) {
          setState((previous) => ({
            key: location.key,
            results: { ...(previous.key === location.key ? previous.results : {}), [id]: result },
          }))
        }
      }).catch(() => {
        if (!controller.signal.aborted) {
          setState((previous) => ({
            key: location.key,
            results: { ...(previous.key === location.key ? previous.results : {}), [id]: { status: 'error' } },
          }))
        }
      })
    }
    return () => controllers.forEach((controller) => controller.abort())
  }, [location.key, pathname, requests])

  const profile = Object.assign({}, ...Object.values(sections).map(({ data }) => data))
  return (
    <OwnerProfileContext value={{
      profile,
      sections,
      retry: (id) => {
        setState((previous) => ({
          key: previous.key,
          results: { ...previous.results, [id]: { status: 'loading' } },
        }))
        setRequests((previous) => ({ ...previous, [id]: (previous[id] ?? 0) + 1 }))
      },
    }}>
      {children}
    </OwnerProfileContext>
  )
}
