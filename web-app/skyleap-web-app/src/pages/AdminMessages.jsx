import { useState } from 'react'
import { Link, useOutletContext } from 'react-router'
import ChatPanel from '../features/chat/ChatPanel.jsx'
import { useMessages } from '../features/chat/useMessages.js'
import './AdminMessages.css'

function formatTimestamp(sentAt, today) {
  const date = new Date(sentAt)
  return date.toDateString() === today
    ? date.toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit' })
    : date.toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
}

export default function AdminMessages() {
  const { conversations, unreadLabel, loading, error, hasMore, loadMore, refresh, retry, recordReply } = useOutletContext()
  const [selectedId, setSelectedId] = useState(null)
  const [search, setSearch] = useState('')
  const [today] = useState(() => new Date().toDateString())
  const selected = conversations.find(({ id }) => id === selectedId)
  const history = useMessages(selected?.id, { admin: true })
  const searchTerm = search.trim().toLowerCase()
  const visible = conversations.filter(({ name, id }) =>
    (name + ' ' + id).toLowerCase().includes(searchTerm))

  async function reply(text) {
    const saved = await history.onSend(text)
    recordReply(saved)
  }

  function refreshInbox() {
    refresh()
    if (selected) history.retry()
  }

  return (
    <div className="container admin-messages">
      <header className="admin-messages__header">
        <div className="page-head__title-group">
          <p className="eyebrow">/admin/messages</p>
          <h1 className="page-head__title">Messages</h1>
        </div>
        <Link to="/admin" className="btn btn--outline">Portfolio management</Link>
      </header>

      <div className="admin-messages__workspace">
        <aside className="admin-messages__inbox" aria-label="Visitor conversations">
          <div className="admin-messages__inbox-header">
            <div className="admin-messages__inbox-title">
              <h2>Inbox</h2>
              {conversations.length > 0 && <span>{unreadLabel} unread</span>}
              <button type="button" className="btn btn--outline" onClick={refreshInbox} disabled={loading}>
                Refresh
              </button>
            </div>
            <label className="admin-messages__search">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
                <circle cx="10.5" cy="10.5" r="6.5" />
                <path d="m16 16 4.5 4.5" />
              </svg>
              <input type="search" aria-label="Search loaded conversations" placeholder="Search by name or user ID" value={search}
                onChange={(event) => setSearch(event.target.value)} />
            </label>
          </div>

          <ul className="admin-messages__list" aria-busy={loading}>
            {visible.map((conversation) => (
              <li key={conversation.id}>
                <button type="button" className="admin-messages__conversation"
                  aria-current={selectedId === conversation.id ? 'true' : undefined}
                  onClick={() => setSelectedId(conversation.id)}>
                  <span className="admin-messages__avatar" aria-hidden="true">{conversation.initials}</span>
                  <span className="admin-messages__summary">
                    <span className="admin-messages__name">{conversation.name}</span>
                    <span className="admin-messages__snippet">{conversation.snippet}</span>
                  </span>
                  <span className="admin-messages__metadata">
                    <time dateTime={conversation.sentAt}>{formatTimestamp(conversation.sentAt, today)}</time>
                    {conversation.unread > 0 && <span className="admin-messages__unread"
                      aria-label={conversation.unread + ' unread messages'}>{conversation.unread}</span>}
                  </span>
                </button>
              </li>
            ))}
          </ul>
          <div className="admin-messages__actions" aria-live="polite">
            {loading && <p>Loading conversations...</p>}
            {error && <>
              <p role="alert">{error}</p>
              <button className="btn btn--outline" type="button" onClick={retry}>Retry</button>
            </>}
            {!loading && !error && visible.length === 0 && (
              <p>{searchTerm ? 'No matches in loaded conversations.' : 'No conversations yet.'}</p>
            )}
            {!loading && !error && hasMore && (
              <button className="btn btn--outline" type="button" onClick={loadMore}>Load more</button>
            )}
          </div>
        </aside>

        {selected ? (
          <ChatPanel key={selected.id} name={selected.name} initials={selected.initials} {...history}
            onSend={reply} placeholder="Write a reply…"
            disabled={history.loading || Boolean(history.error) || !history.messages.length} />
        ) : (
          <section className="admin-messages__placeholder" aria-label="Conversation">
            <h2>Select a conversation</h2>
            <p>Choose a visitor from the inbox to read their messages.</p>
          </section>
        )}
      </div>
    </div>
  )
}
