import { Navigate, Outlet, useLocation } from 'react-router'

import { useAuth } from './AuthContext'
import { returnPathFrom } from './returnPath'

/**
 * Log in and sign up are for signed-out learners. A signed-in one goes to the screen they first
 * asked for (kept by RequireAuth), or else the first mode.
 */
export function GuestOnly() {
  const { status } = useAuth()
  const location = useLocation()
  if (status === 'checking') return null
  if (status === 'signed-in') return <Navigate to={returnPathFrom(location)} replace />
  return <Outlet />
}
