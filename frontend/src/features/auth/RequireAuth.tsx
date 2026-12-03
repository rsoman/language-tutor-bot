import { Navigate, Outlet, useLocation } from 'react-router'

import { useAuth } from './AuthContext'

/** Every app screen needs a signed-in learner (spec 012). Signed out, the learner goes to /login. */
export function RequireAuth() {
  const { status } = useAuth()
  const location = useLocation()
  // Nothing to show until we know: no flash of the app or of the login screen.
  if (status === 'checking') return null
  if (status === 'signed-out') {
    const from = `${location.pathname}${location.search}`
    return <Navigate to="/login" replace state={{ from }} />
  }
  return <Outlet />
}
