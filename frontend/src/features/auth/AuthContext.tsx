// Who is signed in, for the whole app (spec 012). The rest of the app sees only "signed in as
// <email>" or "signed out" (architecture.md: one auth module).
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react'

import { setApiAuth } from '../../api/client'
import { modes } from '../modes/modes'
import type { AuthService, AuthUser } from './authService'
import { createAuthService } from './createAuthService'
import { SessionExpiredDialog } from './SessionExpiredDialog'

type AuthStatus = 'checking' | 'signed-in' | 'signed-out'

type AuthContextValue = {
  status: AuthStatus
  user: AuthUser | null
  service: AuthService
  /** Call after a successful sign-in or sign-up on a login screen. */
  signedIn: (user: AuthUser) => void
  signOut: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

type AuthProviderProps = {
  children: ReactNode
  /** Tests may pass their own service; the app picks one at build time. */
  service?: AuthService
}

function sameEmail(first: string, second: string): boolean {
  return first.toLowerCase() === second.toLowerCase()
}

export function AuthProvider({ children, service: givenService }: AuthProviderProps) {
  const [service] = useState(() => givenService ?? createAuthService())
  const [status, setStatus] = useState<AuthStatus>('checking')
  const [user, setUser] = useState<AuthUser | null>(null)
  const [popupOpen, setPopupOpen] = useState(false)

  // Refs, because the API client calls these outside React's render cycle.
  const userRef = useRef<AuthUser | null>(null)
  const pendingLogin = useRef<{ promise: Promise<boolean>; resolve: () => void } | null>(null)

  const signedIn = useCallback((signedInUser: AuthUser) => {
    userRef.current = signedInUser
    setUser(signedInUser)
    setStatus('signed-in')
  }, [])

  // Ask the service once, on start, whether its cookies hold a session.
  useEffect(() => {
    let cancelled = false
    service
      .currentUser()
      .catch(() => null) // The service is down: show the login screen, which says so on submit.
      .then((current) => {
        if (cancelled) return
        if (current) {
          signedIn(current)
        } else {
          setStatus('signed-out')
        }
      })
    return () => {
      cancelled = true
    }
  }, [service, signedIn])

  // Several calls failing at once share one popup and one wait (spec 012).
  const onUnauthorized = useCallback((): Promise<boolean> => {
    if (!userRef.current) return Promise.resolve(false)
    if (!pendingLogin.current) {
      let resolve: () => void = () => {}
      const promise = new Promise<boolean>((done) => {
        resolve = () => done(true)
      })
      pendingLogin.current = { promise, resolve }
      setPopupOpen(true)
    }
    return pendingLogin.current.promise
  }, [])

  useEffect(() => {
    setApiAuth({ getToken: () => service.getToken(), onUnauthorized })
    return () => setApiAuth(null)
  }, [service, onUnauthorized])

  const loggedInAgain = useCallback((again: AuthUser) => {
    const before = userRef.current
    if (!before || !sameEmail(before.email, again.email)) {
      // A different learner: a full page load drops everything on screen, so one learner
      // never sees another's work (spec 012).
      window.location.assign(modes[0].path)
      return
    }
    setPopupOpen(false)
    pendingLogin.current?.resolve()
    pendingLogin.current = null
  }, [])

  const signOut = useCallback(async () => {
    await service.signOut()
    // A full page load, not a route change, so nothing from this session stays in memory.
    window.location.assign('/login')
  }, [service])

  const value = useMemo(
    () => ({ status, user, service, signedIn, signOut }),
    [status, user, service, signedIn, signOut],
  )

  return (
    <AuthContext.Provider value={value}>
      {/* While the popup is open the screen behind is inert: no clicks, no focus, hidden from
          screen readers (a modal dialog). */}
      <div inert={popupOpen} aria-hidden={popupOpen ? true : undefined}>
        {children}
      </div>
      {popupOpen && user && (
        <SessionExpiredDialog service={service} email={user.email} onLoggedIn={loggedInAgain} />
      )}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth must be used inside AuthProvider')
  return value
}
