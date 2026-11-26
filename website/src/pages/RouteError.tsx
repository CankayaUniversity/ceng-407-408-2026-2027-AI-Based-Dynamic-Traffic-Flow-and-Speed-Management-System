import { isRouteErrorResponse, useRouteError } from 'react-router-dom'
import { Emblem } from '../components/layout/Logo'

export function RouteError() {
  const error = useRouteError()
  const message = isRouteErrorResponse(error)
    ? `${error.status} · ${error.statusText}`
    : error instanceof Error
      ? error.message
      : 'Unexpected error'

  return (
    <div className="flex min-h-dvh items-center justify-center bg-canvas px-6">
      <div className="max-w-md text-center">
        <Emblem className="mx-auto size-12" />
        <h1 className="mt-6 text-2xl font-extrabold tracking-tight text-ink">Something went wrong</h1>
        <p className="mt-3 font-mono text-sm text-muted">{message}</p>
        <a
          href="/"
          className="mt-8 inline-flex items-center rounded-xl bg-ink px-5 py-3 text-sm font-semibold text-white transition-colors hover:bg-slate-800"
        >
          Reload home page
        </a>
      </div>
    </div>
  )
}
