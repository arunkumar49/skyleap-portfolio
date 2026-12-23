import { Link } from 'react-router'
import { profile } from '../../content/site.js'
import { useOwnerProfile } from '../../features/owner/index.js'
import { navItems } from './navItems.js'
import './SiteFooter.css'

export default function SiteFooter() {
  const year = new Date().getFullYear()
  const { profile: owner, sections } = useOwnerProfile()

  return (
    <footer className="site-footer">
      <div className="container site-footer__inner">
        <span className="site-footer__credit">
          Built by {owner.name ?? (sections.hero?.status === 'missing' ? profile.name : 'Portfolio')}
          {owner?.locationShort && ` · ${owner.locationShort}`} · © {year}
        </span>
        <div className="site-footer__links">
          {navItems.map((item) => (
            <Link key={item.to} to={item.to}>
              {item.label}
            </Link>
          ))}
          {owner.links?.linkedin && (
            <a href={owner.links.linkedin} target="_blank" rel="noreferrer">
              LinkedIn ↗
            </a>
          )}
          {owner.links?.github && (
            <a href={owner.links.github} target="_blank" rel="noreferrer">
              GitHub ↗
            </a>
          )}
        </div>
      </div>
    </footer>
  )
}
