import { useEffect } from 'react'
import { Link } from 'react-router-dom'
import { Container } from './Container'
import { DocumentTitle } from './layout/DocumentTitle'

/**
 * Leaves the React app with a real page load, for paths the server routes to another app (like /simulation/).
 *
 * If React is rendering the target path itself, the server sent the SPA instead of that app (static-only
 * hosting, or the proxy/dashboard is down). Redirecting again would loop, so explain the situation instead.
 */
export function FullPageRedirect({ to, name }: { to: string; name: string }) {
  const servedBySpa = window.location.pathname === to

  useEffect(() => {
    if (!servedBySpa) window.location.replace(to + window.location.search + window.location.hash)
  }, [servedBySpa, to])

  if (!servedBySpa) {
    return (
      <p className="py-20 text-center text-sm text-muted">
        Opening{' '}
        <a href={to} className="font-semibold text-brand">
          {name}
        </a>
        …
      </p>
    )
  }

  return (
    <>
      <DocumentTitle title={name} />
      <section className="bg-grid-light py-20 sm:py-28">
        <Container className="max-w-2xl text-center">
          <p className="font-mono text-sm font-semibold text-brand">{to}</p>
          <h1 className="mt-3 text-3xl font-extrabold tracking-tight text-ink">{name} is not reachable</h1>
          <p className="mt-4 text-base leading-relaxed text-muted">
            This server returned the website instead of the dashboard. The dashboard is a separate Python/Streamlit
            service: it must be running and the web server must forward <code className="font-mono text-ink">{to}</code>{' '}
            (including WebSocket connections) to it. A static upload of the website alone cannot run it. See the README
            section “Simulation dashboard”.
          </p>
          <Link
            to="/"
            className="mt-8 inline-flex items-center rounded-xl bg-ink px-5 py-3 text-sm font-semibold text-white transition-colors hover:bg-slate-800"
          >
            Back to home
          </Link>
        </Container>
      </section>
    </>
  )
}
