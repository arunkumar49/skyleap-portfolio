import { useEffect } from 'react'
import { Outlet, useLocation } from 'react-router'
import { SectionStatus } from '../../features/owner/index.js'
import SiteFooter from './SiteFooter.jsx'
import SiteHeader from './SiteHeader.jsx'
import './Layout.css'

export default function Layout() {
  const { pathname } = useLocation()

  // Client-side navigation keeps the scroll position; start each page at the top.
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [pathname])

  return (
    <div className="layout">
      <SiteHeader />
      <main className="layout__main">
        {pathname !== '/admin' && (
          <div className="container">
            <SectionStatus ids={['hero', 'contact', 'social']} showLoading={false} />
          </div>
        )}
        <Outlet />
      </main>
      <SiteFooter />
    </div>
  )
}
