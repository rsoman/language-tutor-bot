import { Link, useLocation, useNavigate } from 'react-router'

import { useAuth } from './AuthContext'
import styles from './authForm.module.css'
import { AuthLayout } from './AuthLayout'
import { LoginForm } from './LoginForm'
import { fullAddress, returnPathFrom } from './returnPath'

/** /login (spec 012). After logging in, the learner lands on the screen they first asked for. */
export function LoginPage() {
  const { service, signedIn } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const returnPath = returnPathFrom(location)
  const notice = (location.state as { notice?: string } | null)?.notice

  return (
    <AuthLayout title="Log in" subtitle="Welcome back. Log in with your email.">
      {notice && <p className={styles.notice}>{notice}</p>}
      <LoginForm
        service={service}
        googleReturnTo={fullAddress(returnPath)}
        onLoggedIn={(user) => {
          signedIn(user)
          void navigate(returnPath, { replace: true })
        }}
      />
      <p className={styles.footer}>
        New to Vaikhari?{' '}
        <Link to="/signup" state={location.state} className={styles.link}>
          Create an account
        </Link>
      </p>
    </AuthLayout>
  )
}
