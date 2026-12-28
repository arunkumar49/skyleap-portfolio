import { useEffect, useRef, useState } from 'react'
import { continueWith, requestCode, verifyCode } from './session.js'
import google from './google.svg'
import microsoft from './microsoft.svg'
// import amazon from './amazon.ico'
import './AuthCard.css'

const providers = {
  Google: google,
  Microsoft: microsoft,
  // Amazon: amazon,
}

function errorMessage(error) {
  if (error.message === 'AuthNotConfigured') return 'Sign-in is not configured for this site yet.'
  if (error.name === 'CodeMismatchException') return 'That code didn’t match. Please try again.'
  if (error.name === 'ExpiredCodeException') return 'That code expired. Request a new one.'
  if (['LimitExceededException', 'TooManyRequestsException'].includes(error.name)) {
    return 'Too many attempts. Please wait a few minutes and try again.'
  }
  if (error.name === 'NotAuthorizedException') return 'Please start again with a new code.'
  return 'Couldn’t complete sign-in. Check your connection and try again.'
}

export default function AuthCard({
  loading, error, returnTo,
  title = 'Let’s connect',
  description = 'Sign in to send me a message and start a conversation.',
}) {
  const [email, setEmail] = useState('')
  const [step, setStep] = useState(null)
  const [pending, setPending] = useState('')
  const [problem, setProblem] = useState('')
  const [notice, setNotice] = useState('')
  const code = useRef(null)
  const emailInput = useRef(null)
  const busy = Boolean(pending || loading)

  useEffect(() => {
    function reset(event) {
      if (event.persisted) setPending('')
    }
    window.addEventListener('pageshow', reset)
    return () => window.removeEventListener('pageshow', reset)
  }, [])

  async function authenticate(provider) {
    if (busy) return
    setPending(provider)
    setProblem('')
    setNotice('')
    try {
      if (provider !== 'Email') {
        await continueWith(provider, returnTo)
        return
      }
      const address = email.trim()
      const next = step
        ? await verifyCode(address, step, code.current.value.trim())
        : await requestCode(address)
      if (next) {
        setStep(next)
        if (step) setNotice('Account confirmed. Enter the new sign-in code we sent.')
        requestAnimationFrame(() => {
          if (code.current) {
            code.current.value = ''
            code.current.focus()
          }
        })
      }
    } catch (err) {
      setProblem(errorMessage(err))
    }
    setPending('')
  }

  function restart() {
    setStep(null)
    setProblem('')
    setNotice('')
    requestAnimationFrame(() => emailInput.current?.focus())
  }

  return (
    <section className="auth-card" aria-labelledby="auth-title" aria-busy={busy}>
      <span className="auth-lock" aria-hidden="true">
        <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round">
          <rect x="4.5" y="10" width="15" height="11" rx="2.5" />
          <path d="M7.5 10V7a4.5 4.5 0 0 1 9 0v3M12 14.5v2" />
        </svg>
      </span>
      <h1 id="auth-title" tabIndex={-1}>{step ? 'Check your email' : title}</h1>
      <p className="auth-intro">
        {step ? notice || `Enter the code we sent to ${email}.` : description}
      </p>
      {!step && (
        <>
          {Object.entries(providers).map(([name, icon]) => (
            <button key={name} className="btn auth-social" type="button" disabled={busy}
              onClick={() => authenticate(name)}>
              <img src={icon} width="19" height="19" alt="" />
              {pending === name ? 'Connecting…' : `Continue with ${name}`}
            </button>
          ))}
          <div className="auth-divider">or</div>
        </>
      )}
      <form onSubmit={(event) => {
        event.preventDefault()
        authenticate('Email')
      }}>
        <div className="field">
          {step ? (
            <>
              <label htmlFor="auth-code">Verification code</label>
              <input key="code" id="auth-code" ref={code} autoComplete="one-time-code" inputMode="numeric"
                pattern="[0-9]+" maxLength={12} required readOnly={busy} />
            </>
          ) : (
            <>
              <label htmlFor="auth-email">Email address</label>
              <input key="email" id="auth-email" ref={emailInput} type="email" autoComplete="email"
                placeholder="you@example.com" required readOnly={busy} value={email}
                onChange={(event) => setEmail(event.target.value)} />
            </>
          )}
        </div>
        <button type="submit" className="btn btn--primary" disabled={busy}>
          {loading ? 'Checking session…' : pending === 'Email' ? 'Please wait…' : step ? 'Verify code' : 'Continue with Email'}
        </button>
      </form>
      {(problem || error) && <p role="alert">{problem || error}</p>}
      {step ? (
        <button className="auth-back" type="button" disabled={busy} onClick={restart}>Start again</button>
      ) : <p className="auth-note">New here? We’ll create your account automatically.</p>}
    </section>
  )
}
