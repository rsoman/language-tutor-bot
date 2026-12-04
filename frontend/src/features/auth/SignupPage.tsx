import { useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router'

import { useAuth } from './AuthContext'
import styles from './authForm.module.css'
import { AuthLayout } from './AuthLayout'
import { checkLogin, checkNewPassword } from './authMessages'
import { EmailField } from './EmailField'
import { FormError } from './FormError'
import { GoogleButton } from './GoogleButton'
import { PasswordField } from './PasswordField'
import { PasswordRules } from './PasswordRules'
import { fullAddress, returnPathFrom } from './returnPath'
import { useSubmit } from './useSubmit'

/** /signup (spec 012). Email only: we keep no other personal data (security.md). */
export function SignupPage() {
  const { service, signedIn } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const returnPath = returnPathFrom(location)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [again, setAgain] = useState('')
  const { busy, error, setError, submit } = useSubmit()

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const trimmedEmail = email.trim()
    const problem = checkLogin(trimmedEmail, password) ?? checkNewPassword(password, again)
    if (problem) {
      setError(problem)
      return
    }
    void submit(async () => {
      signedIn(await service.signUp(trimmedEmail, password))
      void navigate(returnPath, { replace: true })
    })
  }

  return (
    <AuthLayout
      title="Create an account"
      subtitle="Practise with a tutor that corrects you kindly."
    >
      <form className={styles.form} noValidate onSubmit={handleSubmit}>
        <EmailField value={email} onChange={setEmail} />
        <PasswordField
          label="Password"
          value={password}
          onChange={setPassword}
          autoComplete="new-password"
        />
        <PasswordField
          label="Re-enter password"
          value={again}
          onChange={setAgain}
          autoComplete="new-password"
        />
        <PasswordRules password={password} again={again} />
        <FormError message={error} />
        <button type="submit" className={styles.primary} disabled={busy}>
          {busy ? 'Creating account…' : 'Create account'}
        </button>
        <GoogleButton
          onClick={() => service.signInWithGoogle(fullAddress(returnPath))}
          onError={setError}
        />
      </form>
      <p className={styles.footer}>
        Already have an account?{' '}
        <Link to="/login" state={location.state} className={styles.link}>
          Log in
        </Link>
      </p>
    </AuthLayout>
  )
}
