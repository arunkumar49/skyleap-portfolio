import { useOwnerProfile } from './hooks/useOwnerProfile.js'

const labels = { hero: 'general information' }

export default function SectionStatus({ ids, showLoading = true }) {
  const { sections, retry } = useOwnerProfile()
  return ids.map((id) => {
    const status = sections[id]?.status ?? 'loading'
    const label = labels[id] ?? id
    if (status === 'loading' && showLoading) return <p key={id} role="status">Loading {label}…</p>
    if (status !== 'error') return null
    return (
      <p key={id} role="status">
        Could not load {label}.{' '}
        <button type="button" className="btn btn--outline" onClick={() => retry(id)}>Retry {label}</button>
      </p>
    )
  })
}
