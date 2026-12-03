/// <reference types="vite/client" />

// The VITE_* settings the app reads (see .env.example).
interface ImportMetaEnv {
  /** Neon Auth URL (spec 012). Required unless VITE_AUTH_MODE is "fake". */
  readonly VITE_NEON_AUTH_URL?: string
  /** "fake" only in the test runners: use the fake sign-in service. */
  readonly VITE_AUTH_MODE?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
