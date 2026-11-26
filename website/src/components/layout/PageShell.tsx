import { Outlet, ScrollRestoration, type Location } from 'react-router-dom'
import { Footer } from './Footer'
import { Navbar } from './Navbar'

// Every full page load starts with location.key "default", so scope that key by
// path to avoid restoring one page's scroll position on another.
const scrollKey = (location: Location) =>
  location.key === 'default' ? `default:${location.pathname}` : location.key

export function PageShell() {
  return (
    <div className="flex min-h-dvh flex-col">
      <a
        href="#main-content"
        className="sr-only z-[60] rounded-lg bg-ink px-4 py-2 text-sm font-semibold text-white focus:not-sr-only focus:fixed focus:top-3 focus:left-3"
      >
        Skip to content
      </a>
      <Navbar />
      <main id="main-content" tabIndex={-1} className="flex-1 outline-none">
        <Outlet />
      </main>
      <Footer />
      <ScrollRestoration getKey={scrollKey} />
    </div>
  )
}
