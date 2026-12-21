import { useEffect, useRef, useState } from 'react'
import { endSession, useSession } from './session.js'
import './UserMenu.css'

export default function UserMenu() {
  const { user } = useSession()
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(false)
  const menu = useRef(null)
  const trigger = useRef(null)

  useEffect(() => {
    if (!open) return
    function outside(event) {
      if (!menu.current?.contains(event.target)) setOpen(false)
    }
    function escape(event) {
      if (event.key === 'Escape') {
        setOpen(false)
        trigger.current?.focus()
      }
    }
    document.addEventListener('pointerdown', outside)
    document.addEventListener('focusin', outside)
    document.addEventListener('keydown', escape)
    return () => {
      document.removeEventListener('pointerdown', outside)
      document.removeEventListener('focusin', outside)
      document.removeEventListener('keydown', escape)
    }
  }, [open])

  if (!user) return null
  const initials = (user.name || user.email || 'User').trim().split(/\s+/)
    .slice(0, 2).map((part) => part[0]).join('').toUpperCase()

  async function logout() {
    setBusy(true)
    setError(false)
    try {
      await endSession()
      setOpen(false)
    } catch {
      setError(true)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="user-menu" ref={menu}>
      <button type="button" className="user-avatar" aria-label="Account" aria-expanded={open}
        ref={trigger} onClick={() => setOpen(!open)}>{initials}</button>
      {open && (
        <div className="user-popover">
          {user.name && <strong>{user.name}</strong>}
          {user.email && <span>{user.email}</span>}
          <button type="button" className="btn btn--outline" disabled={busy} onClick={logout}>
            {busy ? 'Signing out…' : 'Sign out'}
          </button>
          {error && <p role="alert">Couldn’t sign out. Try again.</p>}
        </div>
      )}
    </div>
  )
}
