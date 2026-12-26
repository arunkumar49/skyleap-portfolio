import { useEffect, useRef, useState } from 'react'
import AuthCard from '../features/auth/AuthCard.jsx'
import { useSession } from '../features/auth/session.js'
import ChatPanel from '../features/chat/ChatPanel.jsx'
import CopyEmailButton from '../components/CopyEmailButton.jsx'
import { TagList } from '../components/Tag.jsx'
import { contactTopics, profile } from '../content/site.js'
import { useOwnerProfile } from '../features/owner/index.js'
import './Contact.css'

function previewMessages() {
  const date = new Date()
  const examples = [
    { text: 'Hi! Thanks for reaching out.', outgoing: false, minutesAgo: 5 },
    { text: 'Hi Arun, I’d love to discuss a RAG project with you.', outgoing: true, minutesAgo: 2 },
    { text: 'Sure, tell me a little more about it.', outgoing: false, minutesAgo: 1 },
  ]
  return examples.map(({ text, outgoing, minutesAgo }, index) => ({
    id: `preview-${index}`,
    text,
    outgoing,
    sentAt: new Date(date.getTime() - minutesAgo * 60_000).toISOString(),
  }))
}

export default function Contact() {
  const { user, loading, error } = useSession()
  const gate = useRef(null)
  const locked = !user
  const previous = useRef(locked)
  useEffect(() => {
    if (previous.current !== locked) {
      gate.current.querySelector(locked ? '#auth-title' : '.page-head__title')?.focus()
      previous.current = locked
    }
  }, [locked])

  return (
    <div className="contact-gate" ref={gate}>
      <div className="contact-content" inert={locked}>
        <ContactContent key={user?.id ?? 'guest'} user={user} />
      </div>
      <div className="contact-cover" inert={!locked}>
        <AuthCard key={locked ? 'guest' : 'signed-in'} loading={loading} error={error} />
      </div>
    </div>
  )
}

function ContactContent({ user }) {
  const { profile: owner, sections } = useOwnerProfile()
  const preview = import.meta.env.DEV
  const [messages, setMessages] = useState(() => preview ? previewMessages() : [])
  const name = owner.name ?? profile.name
  const initials = owner.initials ?? profile.initials
  const contactMissing = sections.contact?.status === 'missing'
  const recipient = owner.email ?? (contactMissing ? profile.email : null)
  const topics = owner.topics ?? (contactMissing ? contactTopics : [])
  const availability = owner.openTo ?? (contactMissing ? profile.status : null)
  const linkedin = owner.links?.linkedin
  const github = owner.links?.github

  function sendPreviewMessage(text) {
    if (!preview || !user) return
    const sentAt = new Date().toISOString()
    setMessages((previous) => [...previous, {
      id: `preview-${previous.length}`,
      text,
      outgoing: true,
      sentAt,
    }])
  }

  return (
    <section className="container contact-body">
      <div className="contact-sidebar">
        <div className="page-head">
          <div className="page-head__title-group">
            <span className="eyebrow">/contact</span>
            <h1 className="page-head__title" tabIndex={-1}>Get in touch</h1>
          </div>
          <p className="page-head__lede">
            Interested in collaborating on AI, computer vision or web projects, or just want to say hi? Drop me a
            message.
          </p>
        </div>

        <dl className="contact-info">
          {availability && <div className="contact-info__row">
            <dt>Status</dt>
            <dd className="contact-info__status">
              <span className="status-dot" aria-hidden="true" />
              {availability}
            </dd>
          </div>}
          {recipient && <div className="contact-info__row">
            <dt>Email</dt>
            <dd className="contact-info__email">
              <a href={`mailto:${recipient}`}>{recipient}</a>
              <CopyEmailButton email={recipient} className="contact-copy-btn">
                Copy email
              </CopyEmailButton>
            </dd>
          </div>}
          {owner.location && (
            <div className="contact-info__row">
              <dt>Location</dt>
              <dd>
                {owner.location}
                {owner.timezone && (
                  <>
                    <br />
                    <span className="contact-info__sub">{owner.timezone}</span>
                  </>
                )}
              </dd>
            </div>
          )}
          {(linkedin || github) && (
            <div className="contact-info__row">
              <dt>Social</dt>
              <dd className="contact-info__social">
                {linkedin && (
                  <a href={linkedin} target="_blank" rel="noreferrer">
                    LinkedIn profile ↗
                  </a>
                )}
                {github && (
                  <a href={github} target="_blank" rel="noreferrer">
                    GitHub ↗
                  </a>
                )}
              </dd>
            </div>
          )}
          {topics.length > 0 && <div className="contact-info__row contact-info__row--last">
            <dt>Good topics</dt>
            <dd className="contact-info__topics">
              <TagList items={topics} />
            </dd>
          </div>}
        </dl>
      </div>

      <ChatPanel
        name={name}
        initials={initials}
        messages={messages}
        onSend={sendPreviewMessage}
        disabled={!preview || !user}
        notice={preview ? 'Preview · Messages are local to this page.' : 'Messaging is coming soon.'}
      />
    </section>
  )
}
