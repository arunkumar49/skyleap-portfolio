import { sections } from '../model/adminSections.js'

export default function AdminTabs({ active, onSelect, dirty }) {
  function navigate(event, index) {
    const last = sections.length - 1
    const targets = {
      ArrowLeft: index === 0 ? last : index - 1,
      ArrowRight: index === last ? 0 : index + 1,
      Home: 0,
      End: last,
    }
    const next = sections[targets[event.key]]
    if (!next) return
    event.preventDefault()
    onSelect(next.id)
    document.getElementById('tab-' + next.id).focus()
  }

  return (
    <div className="admin-tabs" role="tablist" aria-label="Portfolio sections">
      {sections.map(({ id, label }, index) => (
        <button key={id} id={'tab-' + id} type="button" role="tab"
          aria-selected={active === id} aria-controls={'panel-' + id}
          tabIndex={active === id ? 0 : -1} onClick={() => onSelect(id)}
          onKeyDown={(event) => navigate(event, index)}>
          {label}
          {dirty[id] && <span className="status-dot"><span className="visually-hidden">Unsaved changes</span></span>}
        </button>
      ))}
    </div>
  )
}
