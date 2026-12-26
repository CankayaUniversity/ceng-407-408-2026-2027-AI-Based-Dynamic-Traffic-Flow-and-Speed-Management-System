import { Link } from 'react-router-dom'
import { siteConfig } from '../../data/siteConfig'

/** ARTIS emblem; the dashboard uses the same drawing (traffic_dashboard/assets/emblem.svg). */
export function Emblem({ className = 'size-9' }: { className?: string }) {
  return <img src="/artis-logo.svg" alt="" className={className} />
}

export function Logo({ tone = 'light' }: { tone?: 'light' | 'dark' }) {
  const dark = tone === 'dark'
  return (
    <Link to="/" className="group flex items-center gap-3 rounded-lg" aria-label={`${siteConfig.shortTitle} — home`}>
      <Emblem className="size-9 shrink-0 transition-transform group-hover:scale-[1.04]" />
      <span className="flex flex-col leading-none">
        <span className={`text-lg leading-none font-extrabold tracking-tight ${dark ? 'text-white' : 'text-ink'}`}>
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
