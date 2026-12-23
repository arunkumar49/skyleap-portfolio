import { useEffect, useRef } from 'react'

export default function ConfirmDialog({ prompt, onClose }) {
  const dialog = useRef(null)

  useEffect(() => {
    const element = dialog.current
    element.showModal()
    return () => element.close()
  }, [])

  function close() {
    dialog.current.close()
    onClose()
  }

  return (
    <dialog ref={dialog} className="admin-dialog" role="alertdialog"
      aria-labelledby="admin-dialog-title" aria-describedby="admin-dialog-message"
      onCancel={(event) => {
        event.preventDefault()
        close()
      }}>
      <h2 id="admin-dialog-title">{prompt.title}</h2>
      <p id="admin-dialog-message">{prompt.message}</p>
      <div className="admin-dialog-actions">
        <button type="button" className="btn btn--outline" autoFocus onClick={close}>Cancel</button>
        <button type="button" className={'btn btn--primary' + (prompt.action === 'Delete' ? ' admin-delete' : '')}
          onClick={() => {
            close()
            prompt.confirm()
          }}>{prompt.action}</button>
      </div>
    </dialog>
  )
}
