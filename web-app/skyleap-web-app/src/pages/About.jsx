import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { formatMonth, getExperienceHistory } from '../api/owner.js'
import DetailList from '../components/DetailList.jsx'
import SectionHeading from '../components/SectionHeading.jsx'
import { TagList } from '../components/Tag.jsx'
import { links, personalDetails, profile, skillGroups, writing } from '../content/site.js'
import './About.css'

function DownloadIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M12 3v12M7 10l5 5 5-5M5 21h14" />
    </svg>
  )
}

function Elsewhere() {
  const items = [
    links.linkedin && { label: 'LinkedIn ↗', href: links.linkedin },
    links.github && { label: 'GitHub ↗', href: links.github },
  ].filter(Boolean)

  if (items.length === 0) return null
  return (
    <span className="about-elsewhere">
      {items.map((item) => (
        <a key={item.href} href={item.href} target="_blank" rel="noreferrer">
          {item.label}
        </a>
      ))}
    </span>
  )
}

export default function About() {
  const [experienceState, setExperienceState] = useState({ status: 'loading', items: [] })

  useEffect(() => {
    const controller = new AbortController()
    getExperienceHistory(controller.signal)
      .then((items) => {
        if (!controller.signal.aborted) setExperienceState({ status: 'ready', items })
      })
      .catch(() => {
        if (!controller.signal.aborted) setExperienceState({ status: 'error', items: [] })
      })
    return () => controller.abort()
  }, [])

  const details = [
    ...personalDetails,
    { label: 'Email', value: <a href={`mailto:${profile.email}`}>{profile.email}</a> },
    { label: 'Elsewhere', value: <Elsewhere /> },
  ].filter((item) => item.label !== 'Elsewhere' || links.linkedin || links.github)

  return (
    <>
      <section className="container about-hero">
        <figure className="about-portrait">
          {links.portraitUrl ? (
            <img src={links.portraitUrl} alt={`Portrait of ${profile.name}`} className="about-portrait__img" />
          ) : (
            <div className="about-portrait__placeholder" aria-hidden="true">
              <span>{profile.initials}</span>
            </div>
          )}
          <figcaption className="about-portrait__caption">{profile.location}</figcaption>
        </figure>

        <div className="about-hero__copy">
          <span className="eyebrow">/about</span>
          <h1 className="about-hero__name">{profile.name}</h1>
          <p className="about-hero__role">
            {profile.role} · {profile.company}
          </p>
          <p className="about-hero__intro">{profile.aboutIntro}</p>
          <p className="about-hero__secondary">{profile.aboutSecondary}</p>
          <div className="button-row about-hero__actions">
            {links.resumeUrl && (
              <a href={links.resumeUrl} className="btn btn--primary" download>
                <DownloadIcon />
                Download résumé (PDF)
              </a>
            )}
            <Link to="/contact" className={links.resumeUrl ? 'btn btn--outline' : 'btn btn--primary'}>
              Get in touch
            </Link>
          </div>
        </div>
      </section>

      <section aria-labelledby="pd-title" className="container about-section">
        <SectionHeading id="pd-title">Personal details</SectionHeading>
        <DetailList items={details} />
      </section>

      <section aria-labelledby="sk-title" className="container about-section">
        <SectionHeading id="sk-title">Skills &amp; tools</SectionHeading>
        <div className="skill-groups">
          {skillGroups.map((group) => (
            <div key={group.title} className="skill-group">
              <h3 className="skill-group__title">{group.title}</h3>
              <TagList items={group.items} variant="outline" />
            </div>
          ))}
        </div>
      </section>

      <section aria-labelledby="ex-title" className="container about-section">
        <SectionHeading id="ex-title">Experience</SectionHeading>
        {experienceState.status === 'loading' && <p role="status">Loading experience…</p>}
        {experienceState.status === 'error' && <p role="status">Experience is unavailable. Please try again later.</p>}
        {experienceState.status === 'ready' && experienceState.items.length === 0 && (
          <p>No experience entries yet.</p>
        )}
        <ol className="timeline">
          {experienceState.items.map((item, index) => (
            <li key={`${item.start_date}-${item.job_title}-${item.company}-${index}`} className="timeline__item">
              <span className="timeline__period">
                {formatMonth(item.start_date)} – {item.end_date ? formatMonth(item.end_date) : 'Present'}
              </span>
              <div className="timeline__body">
                <span className="timeline__role">
                  {item.job_title} <span className="timeline__company">· {item.company}</span>
                </span>
                <span className="timeline__summary">{item.description}</span>
              </div>
            </li>
          ))}
        </ol>
      </section>

      {writing.length > 0 && (
        <section aria-labelledby="wr-title" className="container about-section">
          <SectionHeading id="wr-title">Writing</SectionHeading>
          <div className="writing-grid">
            {writing.map((post) => (
              <a key={post.id} href={post.url} className="writing-card">
                <span className="writing-card__meta">
                  <span>{post.category}</span>
                  <span>{post.date}</span>
                </span>
                <span className="writing-card__title">{post.title}</span>
                <span className="writing-card__summary">{post.summary}</span>
                <span className="writing-card__link">Read article →</span>
              </a>
            ))}
          </div>
        </section>
      )}
    </>
  )
}
