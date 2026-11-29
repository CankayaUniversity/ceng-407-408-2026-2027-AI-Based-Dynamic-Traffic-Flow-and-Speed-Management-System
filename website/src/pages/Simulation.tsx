import { ArrowRight, RefreshCw, ServerOff } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Container } from '../components/Container'
import { DocumentTitle } from '../components/layout/DocumentTitle'

/**
 * Static-SPA fallback shown ONLY when `/simulation` is served without the
 * reverse proxy / Streamlit backend (e.g., opening `dist/` on a static-only host).
 * In development (Vite proxy) and production (Nginx/Caddy), `/simulation/` is
 * routed directly to the Streamlit dashboard before React's SPA fallback runs.
 */
export function Simulation() {
  return (
    <>
      <DocumentTitle title="Eskişehir Road Simulation" />
      <section className="relative isolate overflow-hidden bg-panel text-white">
        <div className="bg-grid-dark absolute inset-0 -z-10 [mask-image:radial-gradient(ellipse_at_top,black_30%,transparent_75%)]" />
        <Container className="py-16 sm:py-24">
          <div className="max-w-3xl">
            <div className="inline-flex items-center gap-2 rounded-full border border-amber-400/30 bg-amber-400/10 px-3.5 py-1.5 font-mono text-xs font-semibold text-amber-200">
              <ServerOff className="size-3.5" aria-hidden="true" />
              Reverse proxy required for /simulation/
            </div>
            <h1 className="mt-5 text-3xl font-extrabold tracking-tight sm:text-4xl">
              Eskişehir Road Simulation Dashboard
            </h1>
            <p className="mt-4 text-base leading-relaxed text-slate-300">
              The interactive Streamlit dashboard is mounted on the same origin at{' '}
              <code className="rounded bg-white/10 px-1.5 py-0.5 font-mono text-sm text-sky-200">/simulation/</code>.
              You are seeing this static fallback page because the reverse proxy to the Python Streamlit service on
              port <code className="rounded bg-white/10 px-1.5 py-0.5 font-mono text-sm text-sky-200">8503</code> is
              not active on this host.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <a
                href="/simulation/"
                className="inline-flex items-center gap-2 rounded-xl bg-white px-5 py-3 text-sm font-semibold text-ink transition-colors hover:bg-slate-100"
              >
                <RefreshCw className="size-4" aria-hidden="true" />
                Open /simulation/
              </a>
              <Link
                to="/"
                className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/5 px-5 py-3 text-sm font-semibold text-white transition-colors hover:bg-white/10"
              >
                Back to homepage
                <ArrowRight className="size-4" aria-hidden="true" />
              </Link>
            </div>
            <div className="mt-8 rounded-xl border border-white/10 bg-white/5 p-5 font-mono text-xs leading-relaxed text-slate-300">
              <p className="font-semibold text-white">Local development (start both services):</p>
              <p className="mt-2">1. python -m streamlit run traffic_dashboard/app.py</p>
              <p className="mt-1">2. npm run dev</p>
              <p className="mt-2 text-slate-400">
                Production deployments must route /simulation/ (including WebSockets) to Streamlit using
                deploy/nginx.conf or deploy/Caddyfile.
              </p>
            </div>
          </div>
        </Container>
      </section>
    </>
  )
}
