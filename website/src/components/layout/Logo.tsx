import { Link } from 'react-router-dom'
import { siteConfig } from '../../data/siteConfig'

/** Project emblem: a variable-speed-limit sign above a three-segment, status-coloured road. */
export function Emblem({ className = 'size-9' }: { className?: string }) {
  return (
    <svg viewBox="0 0 40 40" className={className} aria-hidden="true">
      <rect width="40" height="40" rx="10" fill="#0B1220" />
      <rect x="19.25" y="19" width="1.5" height="6" rx="0.75" fill="#64748B" />
      <circle cx="20" cy="13.5" r="6" fill="#FFFFFF" stroke="#CC3311" strokeWidth="2.25" />
      <rect x="16.75" y="12.6" width="6.5" height="1.8" rx="0.9" fill="#0B1220" />
      <rect x="6" y="26.5" width="8.4" height="5" rx="1.5" fill="#0072B2" />
      <rect x="15.8" y="26.5" width="8.4" height="5" rx="1.5" fill="#E69F00" />
      <rect x="25.6" y="26.5" width="8.4" height="5" rx="1.5" fill="#CC3311" />
    </svg>
  )
}

export function Logo({ tone = 'light' }: { tone?: 'light' | 'dark' }) {
  const dark = tone === 'dark'
  return (
    <Link to="/" className="group flex items-center gap-3 rounded-lg" aria-label={`${siteConfig.shortTitle} — home`}>
      <Emblem className="size-9 shrink-0 transition-transform group-hover:scale-[1.04]" />
      <span className="flex flex-col leading-none">
        <span className={`text-[0.95rem] font-extrabold tracking-tight ${dark ? 'text-white' : 'text-ink'}`}>
          {siteConfig.shortTitle}
        </span>
        <span
          className={`mt-1 font-mono text-[0.65rem] font-medium tracking-wide uppercase ${
            dark ? 'text-slate-400' : 'text-subtle'
          }`}
        >
          Çankaya · CENG 407/408
        </span>
      </span>
    </Link>
  )
}
