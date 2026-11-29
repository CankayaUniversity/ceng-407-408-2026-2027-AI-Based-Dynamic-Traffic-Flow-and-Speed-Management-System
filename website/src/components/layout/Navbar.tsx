import { ChevronRight, Menu, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { NavLink, useLocation } from 'react-router-dom'
import { navItems, siteConfig } from '../../data/siteConfig'
import { GithubIcon } from '../BrandIcons'
import { ConfigurableLink } from '../ConfigurableLink'
import { Container } from '../Container'
import { Logo } from './Logo'

const MOBILE_NAV_ID = 'mobile-navigation'

export function Navbar() {
  const { pathname } = useLocation()
  // Tying the open state to the current path closes the drawer on any navigation, including back/forward.
  const [openPath, setOpenPath] = useState<string | null>(null)
  const open = openPath === pathname
  const close = () => setOpenPath(null)

  useEffect(() => {
    if (!open) return

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpenPath(null)
    }
    const desktop = window.matchMedia('(min-width: 768px)')
    const onBreakpoint = (event: MediaQueryListEvent) => {
      if (event.matches) setOpenPath(null)
    }
    const previousOverflow = document.body.style.overflow

    document.body.style.overflow = 'hidden'
    window.addEventListener('keydown', onKeyDown)
    desktop.addEventListener('change', onBreakpoint)

    return () => {
      document.body.style.overflow = previousOverflow
      window.removeEventListener('keydown', onKeyDown)
      desktop.removeEventListener('change', onBreakpoint)
    }
  }, [open])

  return (
    <>
      <header className="sticky top-0 z-50 border-b border-line bg-white/95 backdrop-blur-md">
        <Container className="flex h-16 items-center justify-between gap-4">
          <Logo />

          <nav aria-label="Primary" className="hidden md:block">
            <ul className="flex items-center gap-1">
              {navItems.map((item) => (
                <li key={item.to}>
                  {item.documentNavigation ? (
                    <a
                      href={item.to}
                      className="relative flex h-16 items-center px-3.5 text-sm font-semibold text-muted transition-colors hover:text-ink"
                    >
                      {item.label}
                    </a>
                  ) : (
                    <NavLink
                      to={item.to}
                      end={item.to === '/'}
                      className={({ isActive }) =>
                        `relative flex h-16 items-center px-3.5 text-sm font-semibold transition-colors ${
                          isActive ? 'text-ink' : 'text-muted hover:text-ink'
                        }`
                      }
                    >
                      {({ isActive }) => (
                        <>
                          {item.label}
                          <span
                            aria-hidden="true"
                            className={`absolute inset-x-3 -bottom-px h-0.5 rounded-full bg-brand transition-opacity ${
                              isActive ? 'opacity-100' : 'opacity-0'
                            }`}
                          />
                        </>
                      )}
                    </NavLink>
                  )}
                </li>
              ))}
            </ul>
          </nav>

          <div className="flex items-center gap-2">
            <ConfigurableLink
              href={siteConfig.githubUrl}
              ariaLabel="GitHub repository"
              pendingLabel="Repository link coming soon"
              className="hidden items-center gap-2 rounded-lg border border-line bg-white px-3 py-1.5 text-sm font-semibold transition-colors sm:inline-flex"
              linkClassName="text-ink hover:border-slate-300 hover:bg-slate-50"
              pendingClassName="text-subtle"
            >
              <GithubIcon className="size-4" />
              GitHub
            </ConfigurableLink>

            <button
              type="button"
              className="inline-flex size-10 items-center justify-center rounded-lg border border-line bg-white text-ink transition-colors hover:bg-slate-50 md:hidden"
              aria-expanded={open}
              aria-controls={MOBILE_NAV_ID}
              aria-label={open ? 'Close navigation menu' : 'Open navigation menu'}
              onClick={() => setOpenPath(open ? null : pathname)}
            >
              {open ? <X className="size-5" aria-hidden="true" /> : <Menu className="size-5" aria-hidden="true" />}
            </button>
          </div>
        </Container>
      </header>

      <div id={MOBILE_NAV_ID} className={open ? 'md:hidden' : 'hidden'}>
        <div className="fixed inset-x-0 top-16 bottom-0 z-40 bg-slate-950/40 backdrop-blur-[2px]" onClick={close} aria-hidden="true" />
        <nav aria-label="Mobile" className="fixed inset-x-0 top-16 z-50 border-b border-line bg-white shadow-xl shadow-slate-900/10">
          <Container className="py-4">
            <ul className="flex flex-col gap-1">
              {navItems.map((item) => (
                <li key={item.to}>
                  {item.documentNavigation ? (
                    <a
                      href={item.to}
                      onClick={close}
                      className="flex items-center justify-between rounded-xl px-4 py-3 text-base font-semibold text-ink transition-colors hover:bg-slate-50"
                    >
                      {item.label}
                      <ChevronRight className="size-4 opacity-60" aria-hidden="true" />
                    </a>
                  ) : (
                    <NavLink
                      to={item.to}
                      end={item.to === '/'}
                      onClick={close}
                      className={({ isActive }) =>
                        `flex items-center justify-between rounded-xl px-4 py-3 text-base font-semibold transition-colors ${
                          isActive ? 'bg-brand-soft text-brand-strong' : 'text-ink hover:bg-slate-50'
                        }`
                      }
                    >
                      {item.label}
                      <ChevronRight className="size-4 opacity-60" aria-hidden="true" />
                    </NavLink>
                  )}
                </li>
              ))}
            </ul>
            <div className="mt-4 border-t border-line pt-4">
              <ConfigurableLink
                href={siteConfig.githubUrl}
                ariaLabel="GitHub repository"
                pendingLabel="Repository link coming soon"
                className="flex w-full items-center justify-center gap-2 rounded-xl border border-line px-4 py-3 text-sm font-semibold"
                linkClassName="text-ink hover:bg-slate-50"
                pendingClassName="text-subtle"
              >
                <GithubIcon className="size-4" />
                GitHub Repository
              </ConfigurableLink>
            </div>
          </Container>
        </nav>
      </div>
    </>
  )
}
