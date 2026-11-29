import { ArrowLeft, Signpost } from 'lucide-react'
import { Link, useLocation } from 'react-router-dom'
import { Container } from '../components/Container'
import { DocumentTitle } from '../components/layout/DocumentTitle'
import { navItems } from '../data/siteConfig'

export function NotFound() {
  const { pathname } = useLocation()

  return (
    <>
      <DocumentTitle title="Page not found" />
      <section className="bg-grid-light py-20 sm:py-28">
        <Container className="flex flex-col items-center text-center">
          <span className="flex size-14 items-center justify-center rounded-2xl bg-panel text-sky-300">
            <Signpost className="size-6" aria-hidden="true" />
          </span>
          <p className="mt-6 font-mono text-sm font-semibold text-brand">404 · Route not found</p>
          <h1 className="mt-3 text-3xl font-extrabold tracking-tight text-ink sm:text-4xl">This segment is off the corridor</h1>
          <p className="mt-4 max-w-md text-base leading-relaxed text-muted">
            No page exists at <code className="rounded bg-white px-1.5 py-0.5 font-mono text-sm text-ink">{pathname}</code>.
            Pick one of the main routes below.
          </p>
          <ul className="mt-8 flex flex-wrap justify-center gap-2">
            {navItems.map((item) => (
              <li key={item.to}>
                {item.documentNavigation ? (
                  <a
                    href={item.to}
                    className="inline-flex items-center rounded-lg border border-line bg-white px-4 py-2 text-sm font-semibold text-ink transition-colors hover:border-slate-300 hover:bg-slate-50"
                  >
                    {item.label}
                  </a>
                ) : (
                  <Link
                    to={item.to}
                    className="inline-flex items-center rounded-lg border border-line bg-white px-4 py-2 text-sm font-semibold text-ink transition-colors hover:border-slate-300 hover:bg-slate-50"
                  >
                    {item.label}
                  </Link>
                )}
              </li>
            ))}
          </ul>
          <Link
            to="/"
            className="mt-8 inline-flex items-center gap-2 text-sm font-semibold text-brand transition-colors hover:text-brand-strong"
          >
            <ArrowLeft className="size-4" aria-hidden="true" />
            Back to home
          </Link>
        </Container>
      </section>
    </>
  )
}
