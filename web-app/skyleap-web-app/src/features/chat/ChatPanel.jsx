import { Fragment, useEffect, useId, useRef, useState } from 'react'
import './ChatPanel.css'

export default function ChatPanel({ name, initials, messages, onSend, disabled = false, notice,
  loading, error, retry, subtitle = 'Private conversation', placeholder = 'Write a message…' }) {
  const [draft, setDraft] = useState('')
  const [today] = useState(() => new Date().toDateString())
  const history = useRef(null)
  const composer = useRef(null)
  const titleId = useId()
  const canSend = !disabled && Boolean(draft.trim())

  useEffect(() => {
    const element = history.current
    element.scrollTop = element.scrollHeight
  }, [messages])

  function send(event) {
    event.preventDefault()
    if (!canSend) return
    onSend(draft.trim())
    setDraft('')
    composer.current.focus()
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
      </header>

      <div className="chat-panel__history" ref={history} role="log" aria-label="Conversation history" tabIndex={0}>
        {loading && <p className="chat-panel__empty">Loading messages…</p>}
        {error && <div className="chat-panel__empty" role="alert">
          <p>{error}</p>
          <button type="button" className="btn btn--outline" onClick={retry}>Retry</button>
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
        {notice && <p className="chat-panel__notice">{notice}</p>}
        {onSend && <div className="chat-panel__input-row">
          <textarea
            ref={composer}
            aria-label={placeholder}
            placeholder={placeholder}
            rows={1}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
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
