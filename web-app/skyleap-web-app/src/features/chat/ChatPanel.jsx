import { Fragment, useEffect, useId, useRef, useState } from 'react'
import './ChatPanel.css'

export default function ChatPanel({ name, initials, messages, onSend, disabled = false, notice,
  loading, error, retry, refreshing, refreshError, nameInput, nameRetry,
  subtitle = 'Private conversation', placeholder = 'Write a message…' }) {
  const [draft, setDraft] = useState('')
  const [sending, setSending] = useState(false)
  const [sendError, setSendError] = useState('')
  const pending = useRef(false)
  const [today] = useState(() => new Date().toDateString())
  const history = useRef(null)
  const composer = useRef(null)
  const titleId = useId()
  const canSend = !disabled && !sending && Boolean(draft.trim())

  useEffect(() => {
    const element = history.current
    element.scrollTop = element.scrollHeight
  }, [messages])

  async function send(event) {
    event.preventDefault()
    if (!canSend || pending.current) return
    pending.current = true
    setSending(true)
    setSendError('')
    try {
      await onSend(draft.trim())
      setDraft('')
      composer.current?.focus()
    } catch (error) {
      setSendError(error.status === 401 ? 'Your session expired. Sign in again.'
        : error.status === 409 ? 'Conversation changed. Refresh and review the latest messages before sending again.'
        : error.status === 404 ? 'This conversation is no longer available.'
        : error.status === 403 ? 'You do not have permission to reply.'
        : 'Could not confirm delivery. Check your history before trying again.')
    } finally {
      pending.current = false
      setSending(false)
    }
  }

  function handleKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault()
      event.currentTarget.form.requestSubmit()
    }
  }

  return (
    <section className="chat-panel" aria-labelledby={titleId}>
      <header className="chat-panel__header">
        <span className="chat-panel__avatar" aria-hidden="true">{initials}</span>
        <div>
          <h2 id={titleId}>{name}</h2>
          <p>{subtitle}</p>
        </div>
        {retry && <button type="button" className="chat-panel__refresh" aria-label="Refresh messages"
          title="Refresh messages" disabled={refreshing || loading} aria-busy={refreshing}
          onClick={() => { setSendError(''); retry() }}>
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
            strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M20 11a8 8 0 1 0-1.4 5.5M20 5v6h-6" />
          </svg>
        </button>}
      </header>

      <div className="chat-panel__history" ref={history} role="log" aria-label="Conversation history" tabIndex={0}>
        {loading && <p className="chat-panel__empty">Loading messages…</p>}
        {error && <div className="chat-panel__empty" role="alert">
          <p>{error}</p>
          <button type="button" className="btn btn--outline" disabled={refreshing} onClick={retry}>Retry</button>
        </div>}
        {!loading && !error && messages.length === 0 && <p className="chat-panel__empty">No messages yet.</p>}
        {messages.map((message, index) => {
          const date = new Date(message.sentAt)
          const day = date.toDateString()
          const previous = messages[index - 1]
          const showDate = !previous || day !== new Date(previous.sentAt).toDateString()
          return (
            <Fragment key={message.id}>
              {showDate && (
                <div className="chat-panel__date">
                  <time dateTime={message.sentAt}>{day === today ? 'Today' : date.toLocaleDateString(undefined, { dateStyle: 'medium' })}</time>
                </div>
              )}
              <div className={`chat-panel__message${message.outgoing ? ' chat-panel__message--outgoing' : ''}`}>
                <p className="chat-panel__bubble">
                  <span className="chat-panel__sr-only">{message.outgoing ? 'You' : name}: </span>
                  {message.text}
                </p>
                <time dateTime={message.sentAt}>
                  {date.toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit' })}
                </time>
              </div>
            </Fragment>
          )
        })}
      </div>

      <form className="chat-panel__composer" onSubmit={send}>
        {nameRetry && <div className="chat-panel__notice" role="alert">
          Could not load your name. <button className="btn btn--outline" type="button" onClick={nameRetry}>Retry</button>
        </div>}
        {nameInput && <label className="chat-panel__name">
          Your full name
          <input type="text" autoComplete="name" placeholder="Enter your full name" required
            value={nameInput.value} readOnly={sending}
            aria-invalid={Boolean(nameInput.value) && !nameInput.valid}
            onChange={(event) => nameInput.onChange(event.target.value)} />
          <span className="chat-panel__notice">
            {nameInput.value && !nameInput.valid
              ? 'Enter a name of up to 100 characters, without a user ID.'
              : 'This name will appear in the conversation when you send your first message.'}
          </span>
        </label>}
        {notice && <p className="chat-panel__notice">{notice}</p>}
        {refreshError && <p className="chat-panel__notice" role="status">{refreshError}</p>}
        {sendError && <p className="chat-panel__notice" role="alert">{sendError}</p>}
        {sending && <p className="chat-panel__notice" role="status">Sending…</p>}
        {onSend && <div className="chat-panel__input-row">
          <textarea
            ref={composer}
            aria-label={placeholder}
            placeholder={placeholder}
            rows={1}
            value={draft}
            onChange={(event) => {
              setDraft(event.target.value)
              setSendError('')
            }}
            maxLength={2000}
            readOnly={sending}
            onKeyDown={handleKeyDown}
            disabled={disabled}
          />
          <button type="submit" className="chat-panel__send" aria-label="Send message" disabled={!canSend}>
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="m22 2-7 20-4-9-9-4 20-7ZM22 2 11 13" />
            </svg>
          </button>
        </div>}
      </form>
    </section>
  )
}
