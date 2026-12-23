export default function FormActions({ dirty, isNew, saving, notice, onCancel }) {
  return (
    <div className="admin-actions">
      <p role="status">
        {dirty && <span className="status-dot" />}
        {notice ?? (dirty ? 'Unsaved changes' : isNew ? 'Section has not been created yet.' : 'No changes')}
      </p>
      <button className="btn btn--outline" type="button" disabled={!dirty || saving}
        onClick={onCancel}>Cancel</button>
      <button className="btn btn--primary" type="submit"
        disabled={(!dirty && !isNew) || saving}>Save changes</button>
    </div>
  )
}
