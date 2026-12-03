import { Navigate, Route, Routes } from 'react-router'

import { ForgotPasswordPage } from '../features/auth/ForgotPasswordPage'
import { GuestOnly } from '../features/auth/GuestOnly'
import { LoginPage } from '../features/auth/LoginPage'
import { RequireAuth } from '../features/auth/RequireAuth'
import { ResetPasswordPage } from '../features/auth/ResetPasswordPage'
import { SignupPage } from '../features/auth/SignupPage'
import { NotBuiltYet } from '../features/grammar/NotBuiltYet'
import { ModePage } from '../features/modes/ModePage'
import { modes } from '../features/modes/modes'
import { ScenarioPage } from '../features/scenarios/ScenarioPage'
import { scenarioPagePath } from '../features/scenarios/paths'
import { AppLayout } from './AppLayout'

export function AppRoutes() {
  return (
    <Routes>
      {/* Spec 012: log in and sign up are for signed-out learners, every other screen needs a
          signed-in one. The reset pages work either way (the session popup links to them). */}
      <Route element={<GuestOnly />}>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/signup" element={<SignupPage />} />
      </Route>
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/reset-password" element={<ResetPasswordPage />} />
      <Route element={<RequireAuth />}>
        <Route element={<AppLayout />}>
          {modes.map((mode) => (
            <Route key={mode.path} path={mode.path} element={<ModePage mode={mode} />} />
          ))}
          <Route path={scenarioPagePath} element={<ScenarioPage />} />
          {/* Placeholders until specs 007 (lessons) and 008 (tests). */}
          <Route path="/grammar/topics/:topicId/lesson" element={<NotBuiltYet title="Lesson" />} />
          <Route path="/grammar/topics/:topicId/test" element={<NotBuiltYet title="Test" />} />
          <Route path="/grammar/test" element={<NotBuiltYet title="Combination test" />} />
        </Route>
      </Route>
      {/* "/" and any unknown address go to the first mode. */}
      <Route path="*" element={<Navigate to={modes[0].path} replace />} />
    </Routes>
  )
}
