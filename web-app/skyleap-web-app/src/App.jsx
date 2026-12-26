import { lazy, Suspense, useState } from 'react'
import { Navigate, Outlet, Route, Routes } from 'react-router'
import Layout from './components/layout/Layout.jsx'
import About from './pages/About.jsx'
import Contact from './pages/Contact.jsx'
import Home from './pages/Home.jsx'
import NotFound from './pages/NotFound.jsx'
import Projects from './pages/Projects.jsx'
import SignIn from './pages/SignIn.jsx'
import { useSession } from './features/auth/session.js'
import { createPreviewConversations } from './features/chat/previewConversations.js'

const Admin = lazy(() => import('./pages/Admin.jsx'))
const AdminMessages = lazy(() => import('./pages/AdminMessages.jsx'))

function AdminRoute() {
  const { user, loading } = useSession()
  if (loading) return null
  if (!user?.isAdmin) return <Navigate to="/contact" replace />
  return <AdminInbox key={user.id} />
}

function AdminInbox() {
  const [conversations, setConversations] = useState(() => import.meta.env.DEV ? createPreviewConversations() : [])
  const unreadCount = conversations.filter(({ unread }) => unread > 0).length
  return (
    <Suspense fallback={null}>
      <Outlet context={{ conversations, setConversations, unreadCount }} />
    </Suspense>
  )
}

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Home />} />
        <Route path="projects" element={<Projects />} />
        <Route path="about" element={<About />} />
        <Route path="contact" element={<Contact />} />
        <Route path="signin" element={<SignIn />} />
        <Route path="admin" element={<AdminRoute />}>
          <Route index element={<Admin />} />
          <Route path="messages" element={<AdminMessages />} />
        </Route>
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  )
}
