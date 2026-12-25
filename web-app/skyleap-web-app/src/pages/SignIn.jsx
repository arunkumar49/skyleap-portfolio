import { Navigate, useLocation } from 'react-router'
import AuthCard from '../features/auth/AuthCard.jsx'
import { getReturnPath } from '../features/auth/returnPath.js'
import { useSession } from '../features/auth/session.js'
import './SignIn.css'

export default function SignIn() {
  const { user, loading, error } = useSession()
  const { state } = useLocation()
  const returnTo = getReturnPath(state?.returnTo) ?? '/'

  if (user) return <Navigate to={returnTo} replace />

  return (
    <div className="container signin-page">
      <AuthCard
        loading={loading}
        error={error}
        returnTo={returnTo}
        title="Sign in"
        description="Sign in or create an account to connect."
      />
    </div>
  )
}
