import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'

import styles from './authForm.module.css'
import { checkLogin } from './authMessages'
import type { AuthService, AuthUser } from './authService'
import { EmailField } from './EmailField'
import { FormError } from './FormError'
import { GoogleButton } from './GoogleButton'
import { PasswordField } from './PasswordField'
import { useSubmit } from './useSubmit'

type LoginFormProps = {
  service: AuthService
  onLoggedIn: (user: AuthUser) => void
  /** Where Google sends the learner back to, as a full address. */
  googleReturnTo: string
  initialEmail?: string
  /**
   * In the session popup, "Forgot password?" is a full page load, so nothing from the
   * ended session stays on screen (spec 012).
   */
  inPopup?: boolean
}

/** Email, password, Log in, and Google: the login screen and the session popup share it. */
export function LoginForm({
  service,
  onLoggedIn,
  googleReturnTo,
  initialEmail = '',
  inPopup = false,
}: LoginFormProps) {
  const [email, setEmail] = useState(initialEmail)
  const [password, setPassword] = useState('')
  const { busy, error, setError, submit } = useSubmit()

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    // Spaces around a pasted email are never part of it (spec 012).
    const trimmedEmail = email.trim()
    const problem = checkLogin(trimmedEmail, password)
    if (problem) {
      setError(problem)
      return
    }
    void submit(async () => onLoggedIn(await service.signIn(trimmedEmail, password)))
  }

  return (
    <form className={styles.form} noValidate onSubmit={handleSubmit}>
      <EmailField value={email} onChange={setEmail} />
      <PasswordField
        label="Password"
        value={password}
        onChange={setPassword}
        autoComplete="current-password"
        focusOnMount={inPopup}
      />
      <p className={styles.forgot}>
        {inPopup ? (
          <a href="/forgot-password" className={styles.link}>
            Forgot password?
          </a>
        ) : (
          <Link to="/forgot-password" className={styles.link}>
            Forgot password?
          </Link>
        )}
      </p>
      <FormError message={error} />
      <button type="submit" className={styles.primary} disabled={busy}>
        {busy ? 'Logging in…' : 'Log in'}
      </button>
      <GoogleButton onClick={() => service.signInWithGoogle(googleReturnTo)} onError={setError} />
    </form>
  )
}
