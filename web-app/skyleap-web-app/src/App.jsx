import { lazy, Suspense } from 'react'
import { Navigate, Route, Routes } from 'react-router'
import Layout from './components/layout/Layout.jsx'
import About from './pages/About.jsx'
import Contact from './pages/Contact.jsx'
import Home from './pages/Home.jsx'
import NotFound from './pages/NotFound.jsx'
import Projects from './pages/Projects.jsx'
import SignIn from './pages/SignIn.jsx'
import { useSession } from './features/auth/session.js'

const Admin = lazy(() => import('./pages/Admin.jsx'))

function AdminRoute() {
  const { user, loading } = useSession()
  if (loading) return null
  if (!user?.isAdmin) return <Navigate to="/contact" replace />
  return <Suspense fallback={null}><Admin /></Suspense>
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
        <Route path="admin" element={<AdminRoute />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  )
}
