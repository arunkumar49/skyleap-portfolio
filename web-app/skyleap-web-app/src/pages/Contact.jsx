import { useEffect, useRef, useState } from 'react'
import AuthCard from '../features/auth/AuthCard.jsx'
import { displayName, useSession } from '../features/auth/session.js'
import { getDisplayName } from '../features/chat/api.js'
import ChatPanel from '../features/chat/ChatPanel.jsx'
import { useMessages } from '../features/chat/useMessages.js'
import CopyEmailButton from '../components/CopyEmailButton.jsx'
import { TagList } from '../components/Tag.jsx'
import { contactTopics, profile } from '../content/site.js'
import { useOwnerProfile } from '../features/owner/index.js'
import './Contact.css'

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
  const history = useMessages(user?.id, { poll: true })
  const [savedName, setSavedName] = useState(null)
  const [enteredName, setEnteredName] = useState('')
  const [lookupFailed, setLookupFailed] = useState(false)
  const userId = user?.id
  const profileName = displayName(user?.name, userId)
  const needsName = Boolean(userId && !profileName && savedName === '')
  const visitorName = profileName || savedName || displayName(enteredName, userId)

  useEffect(() => {
    if (!userId || profileName || savedName !== null || lookupFailed) return
    const controller = new AbortController()
    const { signal } = controller
    getDisplayName(signal).then((value) => {
      if (!signal.aborted) setSavedName(displayName(value, userId))
    }).catch(() => {
      if (!signal.aborted) setLookupFailed(true)
    })
    return () => controller.abort()
  }, [userId, profileName, savedName, lookupFailed])

  async function send(text) {
    await history.onSend(text, visitorName)
    if (needsName) setSavedName(visitorName)
  }

  const name = owner.name ?? profile.name
  const initials = owner.initials ?? profile.initials
  const contactMissing = sections.contact?.status === 'missing'
  const recipient = owner.email ?? (contactMissing ? profile.email : null)
  const topics = owner.topics ?? (contactMissing ? contactTopics : [])
  const availability = owner.openTo ?? (contactMissing ? profile.status : null)
  const linkedin = owner.links?.linkedin
  const github = owner.links?.github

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
        {...history}
        onSend={user ? send : undefined}
        nameInput={needsName ? { value: enteredName, onChange: setEnteredName, valid: Boolean(visitorName) } : null}
        nameRetry={!profileName && lookupFailed ? () => setLookupFailed(false) : undefined}
        notice={user && !profileName && savedName === null && !lookupFailed ? 'Checking your name…' : undefined}
        disabled={!user || !visitorName || history.loading || Boolean(history.error)}
      />
    </section>
  )
}
