import { Link } from 'react-router'
import DetailList from '../components/DetailList.jsx'
import SectionHeading from '../components/SectionHeading.jsx'
import { TagList } from '../components/Tag.jsx'
import * as fallback from '../content/site.js'
import { formatMonth, SectionStatus, useOwnerProfile } from '../features/owner/index.js'
import './About.css'

function DownloadIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M12 3v12M7 10l5 5 5-5M5 21h14" />
    </svg>
  )
}

function Elsewhere({ socialLinks }) {
  const items = [
    socialLinks.linkedin && { label: 'LinkedIn ↗', href: socialLinks.linkedin },
    socialLinks.github && { label: 'GitHub ↗', href: socialLinks.github },
  ].filter(Boolean)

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
  const { profile: owner, sections } = useOwnerProfile()
  const starter = (id, value) => sections[id]?.status === 'missing' ? value : undefined
  const profile = {
    name: owner.name ?? starter('hero', fallback.profile.name) ?? 'Portfolio',
    initials: owner.initials ?? starter('hero', fallback.profile.initials),
    role: owner.role ?? starter('hero', fallback.profile.role),
    company: owner.company ?? starter('hero', fallback.profile.company),
    email: owner.email ?? starter('contact', fallback.profile.email),
    aboutIntro: owner.bio ?? starter('about', fallback.profile.aboutIntro),
    aboutSecondary: owner.aboutSecondary ?? starter('about', fallback.profile.aboutSecondary),
  }
  const links = sections.hero?.status === 'missing' ? fallback.links : owner
  const skillGroups = owner.skillGroups ?? starter('skills', fallback.skillGroups) ?? []
  const writing = owner.writing ?? starter('writing', fallback.writing) ?? []
  const history = owner.experienceHistory ?? starter('experience', fallback.experience.map((item) => ({
    period: item.period,
    jobTitle: item.role,
    company: item.company,
    description: item.summary,
  })))
  const role = [profile.role, profile.company].filter(Boolean).join(' · ')
  const hasSocialLinks = Boolean(owner.links?.linkedin || owner.links?.github)
  const details = [
    { label: 'Full name', value: profile.name },
    { label: 'Role', value: role },
    { label: 'Based in', value: owner && [owner.location, owner.timezone].filter(Boolean).join(' · ') },
    { label: 'Focus areas', value: owner.focusAreas?.join(' · ') },
    { label: 'Education', value: owner.education ?? starter('education', fallback.background.education) },
    { label: 'Experience', value: owner.experience ?? starter('experience', fallback.background.experience) },
    { label: 'Languages', value: owner.languages ?? starter('about', fallback.background.languages) },
    { label: 'Open to', value: owner.openTo ?? starter('contact', fallback.background.openTo) },
    { label: 'Email', value: profile.email && <a href={`mailto:${profile.email}`}>{profile.email}</a> },
    { label: 'Elsewhere', value: hasSocialLinks ? <Elsewhere socialLinks={owner.links} /> : null },
  ]

  return (
    <>
      <div className="container">
        <SectionStatus ids={['about', 'education', 'experience', 'skills', 'writing']} showLoading={false} />
      </div>
      <section className="container about-hero">
        <figure className="about-portrait">
          {links.portraitUrl ? (
            <img src={links.portraitUrl} alt={`Portrait of ${profile.name}`} className="about-portrait__img" />
          ) : (
            <div className="about-portrait__placeholder" aria-hidden="true">
              <span>{profile.initials}</span>
            </div>
          )}
          {owner?.location && <figcaption className="about-portrait__caption">{owner.location}</figcaption>}
        </figure>

        <div className="about-hero__copy">
          <span className="eyebrow">/about</span>
          <h1 className="about-hero__name">{profile.name}</h1>
          <p className="about-hero__role">
            {role}
          </p>
          <p className="about-hero__intro">{profile.aboutIntro}</p>
          {profile.aboutSecondary && <p className="about-hero__secondary">{profile.aboutSecondary}</p>}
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
        {history?.length === 0 && <p>No experience entries yet.</p>}
        <ol className="timeline">
          {history?.map((item, index) => (
            <li key={`${item.startDate}-${item.jobTitle}-${item.company}-${index}`} className="timeline__item">
              <span className="timeline__period">
                {item.period ?? `${formatMonth(item.startDate)} – ${item.endDate ? formatMonth(item.endDate) : 'Present'}`}
              </span>
              <div className="timeline__body">
                <span className="timeline__role">
                  {item.jobTitle} <span className="timeline__company">· {item.company}</span>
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
