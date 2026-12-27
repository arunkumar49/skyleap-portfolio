import { useSyncExternalStore } from 'react'
import { Amplify } from 'aws-amplify'
import { Hub } from 'aws-amplify/utils'
import {
  autoSignIn, confirmSignIn, confirmSignUp, fetchAuthSession, getCurrentUser, resendSignUpCode,
  signIn, signInWithRedirect, signOut, signUp,
} from 'aws-amplify/auth'
import 'aws-amplify/auth/enable-oauth-listener'
import { HttpError, requestJson } from '../../shared/lib/http.js'
import { getReturnPath, saveSignOutReturnPath, takeSignOutReturnPath } from './returnPath.js'

const userPoolId = import.meta.env.VITE_COGNITO_USER_POOL_ID
const userPoolClientId = import.meta.env.VITE_COGNITO_CLIENT_ID
const domain = import.meta.env.VITE_COGNITO_DOMAIN
const microsoft = import.meta.env.VITE_COGNITO_MICROSOFT_PROVIDER || 'Microsoft'
const callback = new URL('/contact', window.location.origin).href
const configured = Boolean(userPoolId && userPoolClientId && domain && /^[a-z0-9.-]+$/i.test(domain))

const listeners = new Set()
let session = { user: null, loading: configured, error: '' }
let refreshTimer
let revision = 0
let signingOut = false

function subscribe(listener) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export function displayName(value, userId) {
  const name = typeof value === 'string' ? value.trim() : ''
  if (!name || name === userId || [...name].length > 100) return ''
  return /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(name) ? '' : name
}

export function useSession() {
  return useSyncExternalStore(subscribe, () => session)
}

function publish(user, error = '') {
  revision++
  clearTimeout(refreshTimer)
  session = { user, loading: false, error }
  listeners.forEach((listener) => listener())
}

export async function restoreSession() {
  if (!configured || signingOut) return null
  const current = ++revision
  try {
    const { tokens } = await fetchAuthSession()
    if (current !== revision) return session.user
    const claims = tokens?.idToken?.payload
    if (!claims || !tokens.accessToken) {
      publish(null, session.user ? 'Your session expired. Please sign in again.' : session.error)
      return null
    }
    const user = {
      id: claims.sub,
      name: displayName(claims.name, claims.sub) ||
        displayName([claims.given_name, claims.family_name].map((part) => part?.trim()).filter(Boolean).join(' '), claims.sub),
      email: claims.email || '',
      verified: claims.email_verified === true,
      isAdmin: false,
    }
    if (session.user && session.user.id !== user.id) {
      session = { user: null, loading: true, error: '' }
      listeners.forEach((listener) => listener())
    }
    try {
      const { data } = await requestJson('/admin/portfolio/access', {
        signal: AbortSignal.timeout(5000),
        headers: { Authorization: 'Bearer ' + tokens.accessToken.toString() },
      })
      user.isAdmin = data.allowed === true
    } catch {
      // Sign-in remains valid if the API denies access or cannot verify the role.
    }
    if (current !== revision) return session.user
    publish(user)
    const expires = tokens.accessToken.payload.exp * 1000
    refreshTimer = setTimeout(restoreSession, Math.max(10000, expires - Date.now() + 1000))
    return user
  } catch {
    if (current === revision) publish(null, 'Could not restore your session. Please sign in again.')
    return null
  }
}

if (configured) {
  const signOutReturnTo = takeSignOutReturnPath()
  if (window.location.href === callback && signOutReturnTo && signOutReturnTo !== '/contact') {
    window.location.replace(signOutReturnTo)
  }

  Hub.listen('auth', ({ payload }) => {
    if (payload.event === 'customOAuthState') {
      const returnTo = getReturnPath(payload.data)
      if (returnTo && returnTo !== '/contact') window.location.replace(returnTo)
    }
    if (payload.event === 'signedIn') restoreSession()
    if (payload.event === 'signedOut') publish(null)
    if (payload.event === 'signInWithRedirect_failure') {
      publish(null, 'Sign-in was cancelled or unsuccessful. Please try again.')
    }
  })
  Amplify.configure({
    Auth: {
      Cognito: {
        userPoolId, userPoolClientId,
        loginWith: {
          email: true,
          oauth: {
            domain,
            scopes: ['openid', 'email', 'profile'],
            redirectSignIn: [callback],
            redirectSignOut: [callback],
            responseType: 'code',
          },
        },
      },
    },
  })
  restoreSession()
  window.addEventListener('storage', (event) => {
    if (!event.key || event.key.endsWith('.LastAuthUser')) restoreSession()
  })
  window.addEventListener('pageshow', (event) => {
    if (event.persisted) {
      takeSignOutReturnPath()
      restoreSession()
    }
  })
  window.addEventListener('focus', () => {
    if (session.user) restoreSession()
  })
}

function requireConfiguration() {
  if (!configured) throw new Error('AuthNotConfigured')
}

export function continueWith(provider, returnTo) {
  requireConfiguration()
  return signInWithRedirect({
    provider: provider === 'Microsoft' ? { custom: microsoft } : provider,
    customState: getReturnPath(returnTo) ?? undefined,
  })
}

const emailOptions = { authFlowType: 'USER_AUTH', preferredChallenge: 'EMAIL_OTP' }

async function requestSignIn(username) {
  const result = await signIn({ username, options: emailOptions })
  if (result.isSignedIn) return null
  if (result.nextStep.signInStep === 'CONFIRM_SIGN_IN_WITH_EMAIL_CODE') return 'signIn'
  if (result.nextStep.signInStep === 'CONFIRM_SIGN_UP') {
    await resendSignUpCode({ username })
    return 'signUp'
  }
  throw new Error('UnsupportedChallenge')
}

export async function requestCode(username) {
  requireConfiguration()
  // A passwordless pool sends a confirmation code for new accounts.
  try {
    const result = await signUp({
      username, options: { userAttributes: { email: username }, autoSignIn: emailOptions },
    })
    if (result.nextStep.signUpStep === 'CONFIRM_SIGN_UP') return 'signUp'
  } catch (error) {
    if (error.name !== 'UsernameExistsException') throw error
  }
  return requestSignIn(username)
}

export async function verifyCode(username, step, code) {
  if (step === 'signUp') {
    const result = await confirmSignUp({ username, confirmationCode: code })
    if (result.nextStep.signUpStep !== 'COMPLETE_AUTO_SIGN_IN') return requestSignIn(username)
    const login = await autoSignIn()
    if (login.nextStep.signInStep === 'CONFIRM_SIGN_IN_WITH_EMAIL_CODE') return 'signIn'
    if (!login.isSignedIn) throw new Error('UnsupportedChallenge')
  } else {
    const result = await confirmSignIn({ challengeResponse: code })
    if (!result.isSignedIn) throw new Error('UnsupportedChallenge')
  }
  return null
}

export async function getAuthHeaders(path, admin = false) {
  const user = session.user
  if (!user) throw new HttpError(401, path)
  if (admin && !user.isAdmin) throw new HttpError(403, path)
  const { tokens } = await fetchAuthSession()
  if (session.user?.id !== user.id || tokens?.accessToken?.payload.sub !== user.id) {
    throw new HttpError(401, path)
  }
  if (admin && !session.user.isAdmin) throw new HttpError(403, path)
  return { Authorization: 'Bearer ' + tokens.accessToken.toString() }
}

export function getAdminHeaders() {
  return getAuthHeaders('/admin/portfolio/access', true)
}

export function clearAdminAccess() {
  if (session.user?.isAdmin) {
    revision++
    session = { ...session, user: { ...session.user, isAdmin: false } }
    listeners.forEach((listener) => listener())
  }
}

export async function endSession() {
  const { pathname, search, hash } = window.location
  const returnTo = pathname + search + hash
  signingOut = true
  publish(null)
  try {
    takeSignOutReturnPath()
    const currentUser = await getCurrentUser().catch(() => null)
    // Hosted UI sessions do not expose signInDetails.
    if (currentUser && !currentUser.signInDetails) saveSignOutReturnPath(returnTo)
    await signOut()
  } catch (error) {
    takeSignOutReturnPath()
    throw error
  } finally {
    signingOut = false
  }
}
