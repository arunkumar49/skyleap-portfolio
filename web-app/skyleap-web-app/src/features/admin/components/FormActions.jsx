export default function FormActions({ dirty, checked, onCancel }) {
  return (
    <div className="admin-actions">
      <p role="status">
        {dirty && <span className="status-dot" />}
        {checked ? 'Validation passed. Changes are unsaved until the API is connected.'
          : dirty ? 'Unsaved changes' : 'No changes'}
      </p>
      <button className="btn btn--outline" type="button" disabled={!dirty} onClick={onCancel}>Cancel</button>
      <button className="btn btn--primary" type="submit" disabled={!dirty}>Save changes</button>
    </div>
  )
}
