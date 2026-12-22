import { useState } from 'react'
import { useOwnerProfile } from '../features/owner/index.js'
import AdminTabs from '../features/admin/components/AdminTabs.jsx'
import FormActions from '../features/admin/components/FormActions.jsx'
import { sections } from '../features/admin/model/adminSections.js'
import { createDraft } from '../features/admin/model/portfolioDraft.js'
import './Admin.css'

function Editor({ profile }) {
  const [original] = useState(() => createDraft(profile))
  const [draft, setDraft] = useState(original)
  const [active, setActive] = useState('general')
  const [checked, setChecked] = useState({})
  const dirty = {}
  for (const { id } of sections) {
    dirty[id] = JSON.stringify(draft[id]) !== JSON.stringify(original[id])
  }

  function update(id, value) {
    setDraft((previous) => ({ ...previous, [id]: value }))
    setChecked((previous) => ({ ...previous, [id]: false }))
  }

  function validate(event, id) {
    event.preventDefault()
    setChecked((previous) => ({ ...previous, [id]: true }))
  }

  return (
    <div className="admin-editor">
      <AdminTabs active={active} onSelect={setActive} dirty={dirty} />
      {sections.map(({ id, title, Form }, index) => (
        <section key={id} role="tabpanel" id={'panel-' + id} aria-labelledby={'tab-' + id}
          hidden={id !== active}>
          {id === active && (
            <form onSubmit={(event) => validate(event, id)}>
              <div className="admin-body">
                <h2><span>{String(index + 1).padStart(2, '0')}</span>{title}</h2>
                <Form value={draft[id]} onChange={(value) => update(id, value)} />
              </div>
              <FormActions dirty={dirty[id]} checked={checked[id]}
                onCancel={() => update(id, original[id])} />
            </form>
          )}
        </section>
      ))}
    </div>
  )
}

export default function Admin() {
  const { status, profile } = useOwnerProfile()
  return (
    <div className="container admin">
      <div className="page-head__title-group">
        <p className="eyebrow">/admin</p>
        <h1 className="page-head__title">Portfolio management</h1>
        <p className="admin-note"><span className="status-dot" />Local preview. Changes are lost when you leave or reload.</p>
      </div>
      {status === 'error' && <p role="status">Profile unavailable. Showing local portfolio content.</p>}
      {status === 'loading' ? <p role="status">Loading profile…</p> : <Editor profile={profile} />}
    </div>
  )
}
