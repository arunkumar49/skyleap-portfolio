import { useEffect, useRef } from 'react'
import AuthCard from '../features/auth/AuthCard.jsx'
import { restoreSession, useSession } from '../features/auth/session.js'
import CopyEmailButton from '../components/CopyEmailButton.jsx'
import { TagList } from '../components/Tag.jsx'
import { contactTopics, profile } from '../content/site.js'
import { useOwnerProfile } from '../features/owner/index.js'
import './Contact.css'

async function handleSubmit(event, user, recipient) {
  event.preventDefault()
  if (!user) return
  const data = new FormData(event.currentTarget)
  const current = await restoreSession()
  if (!current || current.id !== user.id) return
  const name = data.get('name').trim()
  const email = data.get('email').trim()
  const subject = data.get('subject').trim()
  const message = data.get('message').trim()

  const body = `${message}\n\n— ${name} (${email})`
  const href = `mailto:${recipient}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`
  window.location.href = href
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
  const firstName = owner.firstName ?? (sections.hero?.status === 'missing' ? profile.name.split(' ')[0] : 'there')
  const contactMissing = sections.contact?.status === 'missing'
  const recipient = owner.email ?? (contactMissing ? profile.email : null)
  const topics = owner.topics ?? (contactMissing ? contactTopics : [])
  const availability = owner.openTo ?? (contactMissing ? profile.status : null)
  const linkedin = owner.links?.linkedin
  const github = owner.links?.github

  return (
    <>
      <section className="container contact-head">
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
      </section>

      <section className="container contact-body">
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

        <form className="contact-form" onSubmit={(event) => {
          if (recipient) handleSubmit(event, user, recipient)
          else event.preventDefault()
        }}>
          <div className="contact-form__pair">
            <div className="field">
              <label htmlFor="c-name">Name</label>
              <input id="c-name" name="name" defaultValue={user?.name} type="text" autoComplete="name" placeholder="John Doe" required />
            </div>
            <div className="field">
              <label htmlFor="c-email">Email</label>
              <input
                id="c-email"
                name="email"
                defaultValue={user?.email}
                readOnly={Boolean(user?.verified && user.email)}
                type="email"
                autoComplete="email"
                placeholder="john@example.com"
                required
              />
            </div>
          </div>
          <div className="field">
            <label htmlFor="c-subject">Subject</label>
            <input id="c-subject" name="subject" type="text" placeholder="Collaboration on a RAG project" required />
          </div>
          <div className="field">
            <label htmlFor="c-msg">Message</label>
            <textarea
              id="c-msg"
              name="message"
              rows="6"
              placeholder={`Hello ${firstName}, I’d like to talk about…`}
              required
            />
          </div>
          <div className="contact-form__footer">
            <span className="contact-form__note">All fields are required. Sending opens your email app.</span>
            <button type="submit" className="btn btn--primary" disabled={!recipient}>
              Send message
            </button>
          </div>
        </form>
      </section>
    </>
  )
}
