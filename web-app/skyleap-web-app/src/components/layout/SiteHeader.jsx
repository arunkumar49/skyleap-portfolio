import { Link, NavLink } from 'react-router'
import { profile } from '../../content/site.js'
import { useOwnerProfile } from '../../features/owner/index.js'
import { useSession } from '../../features/auth/session.js'
import UserMenu from '../../features/auth/UserMenu.jsx'
import ThemeToggle from '../ThemeToggle.jsx'
import { navItems } from './navItems.js'
import './SiteHeader.css'

export default function SiteHeader() {
  const { profile: owner, sections } = useOwnerProfile()
  const session = useSession()
  return (
    <header className="site-header">
      <nav aria-label="Primary" className="container site-header__nav">
        <Link to="/" className="site-header__brand">
          <span className="site-header__monogram" aria-hidden="true">
            {owner.initials ?? (sections.hero?.status === 'missing' ? profile.initials : 'P')}
          </span>
          <span className="site-header__name">{owner.name ?? (sections.hero?.status === 'missing' ? profile.name : 'Portfolio')}</span>
        </Link>
        <div className="site-header__links">
          {navItems.map((item) => (
            <NavLink key={item.to} to={item.to} className="site-header__link">
              {item.label}
            </NavLink>
          ))}
          {session.user?.isAdmin && (
            <NavLink to="/admin" className="site-header__link">Admin</NavLink>
          )}
          <ThemeToggle />
          <UserMenu />
        </div>
      </nav>
    </header>
  )
}
