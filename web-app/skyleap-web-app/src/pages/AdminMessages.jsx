import { useState } from 'react'
import { Link, useOutletContext } from 'react-router'
import ChatPanel from '../features/chat/ChatPanel.jsx'
import './AdminMessages.css'

function lastMessage(conversation) {
  return conversation.messages.at(-1)
}

function formatTimestamp(sentAt, today) {
  const date = new Date(sentAt)
  return date.toDateString() === today
    ? date.toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit' })
    : date.toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
}

export default function AdminMessages() {
  const preview = import.meta.env.DEV
  const { conversations, setConversations, unreadCount } = useOutletContext()
  const [selectedId, setSelectedId] = useState(() => preview ? 'rahul' : null)
  const [search, setSearch] = useState('')
  const [today] = useState(() => new Date().toDateString())
  const selected = conversations.find(({ id }) => id === selectedId)
  const searchTerm = search.trim().toLowerCase()
  const visible = conversations
    .filter(({ name, email }) => `${name} ${email}`.toLowerCase().includes(searchTerm))
    .sort((first, second) => lastMessage(second).sentAt.localeCompare(lastMessage(first).sentAt))

  function selectConversation(id) {
    setSelectedId(id)
    setConversations((previous) => previous.map((conversation) =>
      conversation.id === id ? { ...conversation, unread: 0 } : conversation))
  }

  function reply(text) {
    if (!preview || !selected) return
    const sentAt = new Date().toISOString()
    setConversations((previous) => previous.map((conversation) => {
      if (conversation.id !== selectedId) return conversation
      return {
        ...conversation,
        messages: [...conversation.messages, {
          id: `${conversation.id}-${conversation.messages.length}`,
          outgoing: true,
          text,
          sentAt,
        }],
      }
    }))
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
              <span>{unreadCount} unread</span>
            </div>
            <label className="admin-messages__search">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
                <circle cx="10.5" cy="10.5" r="6.5" />
                <path d="m16 16 4.5 4.5" />
              </svg>
              <input type="search" aria-label="Search conversations" placeholder="Search name or email" value={search}
                onChange={(event) => setSearch(event.target.value)} />
            </label>
          </div>

          <ul className="admin-messages__list">
            {visible.map((conversation) => {
              const latest = lastMessage(conversation)
              return (
                <li key={conversation.id}>
                  <button type="button" className="admin-messages__conversation"
                    aria-current={selectedId === conversation.id ? 'true' : undefined}
                    onClick={() => selectConversation(conversation.id)}>
                    <span className="admin-messages__avatar" aria-hidden="true">{conversation.initials}</span>
                    <span className="admin-messages__summary">
                      <span className="admin-messages__name">{conversation.name}</span>
                      <span className="admin-messages__snippet">{latest.outgoing ? 'You: ' : ''}{latest.text}</span>
                    </span>
                    <span className="admin-messages__metadata">
                      <time dateTime={latest.sentAt}>{formatTimestamp(latest.sentAt, today)}</time>
                      {conversation.unread > 0 && <span className="admin-messages__unread" aria-label={`${conversation.unread} unread messages`}>{conversation.unread}</span>}
                    </span>
                  </button>
                </li>
              )
            })}
          </ul>
          {visible.length === 0 && <p className="admin-messages__empty">{searchTerm ? 'No matching conversations.' : 'No conversations yet.'}</p>}
        </aside>

        {selected ? (
          <ChatPanel key={selected.id} name={selected.name} initials={selected.initials}
            subtitle={selected.email} messages={selected.messages} onSend={reply}
            placeholder="Write a reply…" disabled={!preview} notice="Preview · Replies are local to this page." />
        ) : (
          <section className="admin-messages__placeholder" aria-label="Conversation">
            <h2>{preview ? 'Select a conversation' : 'Messaging is coming soon'}</h2>
            <p>{preview ? 'Choose a visitor from the inbox to read and reply.' : 'Visitor conversations will appear here when messaging is connected.'}</p>
          </section>
        )}
      </div>
    </div>
  )
}
