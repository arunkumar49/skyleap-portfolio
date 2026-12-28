import { useEffect, useRef, useState } from 'react'
import { Link, useOutletContext } from 'react-router'
import { getSection, saveSection } from '../features/admin/api/adminApi.js'
import AdminTabs from '../features/admin/components/AdminTabs.jsx'
import ConfirmDialog from '../features/admin/components/ConfirmDialog.jsx'
import FormActions from '../features/admin/components/FormActions.jsx'
import { sections } from '../features/admin/model/adminSections.js'
import { Confirmation } from '../features/admin/model/confirmation.js'
import { createDraft, fromSection, toSection } from '../features/admin/model/portfolioDraft.js'
import './Admin.css'

function loadedSection(id, { data, version }) {
  const draft = data === null ? createDraft()[id] : fromSection(id, data)
  if (data === null && id === 'experience') draft.history = []
  return { draft, original: draft, version }
}

export default function Admin() {
  const { unreadCount, unreadLabel } = useOutletContext()
  const [active, setActive] = useState('general')
  const [records, setRecords] = useState({})
  const [prompt, setPrompt] = useState(null)
  const saving = useRef(new Set())
  const record = records[active]
  const dirty = Object.fromEntries(Object.entries(records).filter(([, entry]) => entry).map(([id, entry]) => [
    id, JSON.stringify(entry.draft) !== JSON.stringify(entry.original),
  ]))

  useEffect(() => {
    if (record) return
    const controller = new AbortController()
    getSection(active, controller.signal).then((result) => {
      if (controller.signal.aborted) return
      setRecords((previous) => ({ ...previous, [active]: loadedSection(active, result) }))
    }).catch(() => {
      if (controller.signal.aborted) return
      setRecords((previous) => ({ ...previous, [active]: { loadError: true } }))
    })
    return () => controller.abort()
  }, [active, record])

  function update(id, changes) {
    setRecords((previous) => ({ ...previous, [id]: { ...previous[id], ...changes } }))
  }

  function retry(id) {
    setRecords((previous) => ({ ...previous, [id]: undefined }))
  }

  async function save(id, entry) {
    if (saving.current.has(id)) return
    saving.current.add(id)
    update(id, { saving: true, notice: 'Saving?' })
    try {
      const saved = await saveSection(id, toSection(id, entry.draft), entry.version)
      const draft = fromSection(id, saved)
      try {
        const latest = await getSection(id)
        if (latest.data === null) throw new Error('Saved section is no longer available')
        update(id, { ...loadedSection(id, latest), notice: 'Saved.', saving: false })
      } catch {
        update(id, { draft, original: draft, notice: 'Saved. Reload the section before editing again.',
          loadError: true, saving: false })
      }
    } catch (error) {
      const notice = error.status === 412
        ? 'This section changed elsewhere. Copy any edits you want to keep before reloading.'
        : error.status === 422 ? 'Some values were rejected. Check the section and try again.'
          : 'Could not save. Your edits are still here.'
      update(id, { notice, saving: false })
    } finally {
      saving.current.delete(id)
    }
  }

  function askToSave(event, id, label) {
    event.preventDefault()
    if (!record || record.saving || (!dirty[id] && record.version !== null)) return
    const action = record.version === null ? 'Save' : 'Update'
    setPrompt({
      title: `${action} ${label}?`,
      message: record.version === null
        ? 'This will create the section in your portfolio.'
        : 'This will save all edits and removals in this section.',
      action,
      confirm: () => save(id, record),
    })
  }

  return (
    <div className="container admin">
      <div className="page-head">
        <div className="page-head__title-group">
          <p className="eyebrow">/admin</p>
          <h1 className="page-head__title">Portfolio management</h1>
        </div>
        <Link to="/admin/messages" className="btn btn--primary"
          aria-label={unreadCount > 0 ? `Messages, ${unreadLabel} unread conversations` : undefined}>
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M21 11.5a8.5 8.5 0 0 1-8.5 8.5H4l2-4.5A8.5 8.5 0 1 1 21 11.5Z" />
            <path d="M9 12h.01m3.5 0h.01M16 12h.01" strokeWidth="2.5" />
          </svg>
          Messages
          {unreadCount > 0 && <span className="admin-messages-badge" aria-hidden="true">{unreadLabel}</span>}
        </Link>
      </div>
      <Confirmation.Provider value={setPrompt}>
        <div className="admin-editor">
          <AdminTabs active={active} onSelect={setActive} dirty={dirty} />
          {sections.map(({ id, label, title, Form }) => (
            <section key={id} role="tabpanel" id={'panel-' + id} aria-labelledby={'tab-' + id}
              hidden={id !== active}>
              {id === active && (
                record?.loadError ? (
                  <div className="admin-body">
                    <p role="status">{record.notice ?? 'Could not load this section.'}</p>
                    <button type="button" className="btn btn--outline" onClick={() => retry(id)}>Reload section</button>
                  </div>
                ) : !record ? <p className="admin-body" role="status">Loading section?</p> : (
                  <form onSubmit={(event) => askToSave(event, id, label)}>
                    <div className="admin-body">
                      <h2>{title}</h2>
                      <fieldset className="admin-form-fields" disabled={record.saving}>
                        <Form value={record.draft}
                          onChange={(draft) => update(id, { draft, notice: null })} />
                      </fieldset>
                    </div>
                    <FormActions dirty={dirty[id]} isNew={record.version === null}
                      saving={record.saving} notice={record.notice}
                      onCancel={() => update(id, { draft: record.original, notice: null })} />
                  </form>
                )
              )}
            </section>
          ))}
        </div>
      </Confirmation.Provider>
      {prompt && <ConfirmDialog prompt={prompt} onClose={() => setPrompt(null)} />}
    </div>
  )
}
