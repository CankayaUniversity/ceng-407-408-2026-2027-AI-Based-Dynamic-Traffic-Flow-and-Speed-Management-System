import type { ReactNode } from 'react'
import { isConfiguredUrl } from '../data/siteConfig'

interface ConfigurableLinkProps {
  href: string
  children: ReactNode
  /** Classes shared by both states. */
  className?: string
  /** Classes applied only when the URL is configured (e.g. hover styles). */
  linkClassName?: string
  /** Classes applied only while the URL is still empty. */
  pendingClassName?: string
  pendingLabel?: string
  ariaLabel?: string
}

/**
 * Renders an external anchor when the URL is configured, otherwise a
 * non-interactive placeholder so the site never ships dead links.
 */
export function ConfigurableLink({
  href,
  children,
  className = '',
  linkClassName = '',
  pendingClassName = '',
  pendingLabel = 'Link coming soon',
  ariaLabel,
}: ConfigurableLinkProps) {
  if (isConfiguredUrl(href)) {
    const isMail = href.startsWith('mailto:')
    return (
      <a
        href={href}
        className={`${className} ${linkClassName}`}
        aria-label={ariaLabel}
        {...(isMail ? {} : { target: '_blank', rel: 'noopener noreferrer' })}
      >
        {children}
      </a>
    )
  }

  return (
    <span
      className={`${className} ${pendingClassName} cursor-not-allowed`}
      role="link"
      aria-disabled="true"
      aria-label={ariaLabel ? `${ariaLabel} (${pendingLabel})` : undefined}
      title={pendingLabel}
    >
      {children}
    </span>
  )
}

export function PendingBadge({ label = 'Coming soon', tone = 'light' }: { label?: string; tone?: 'light' | 'dark' }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 font-mono text-[0.65rem] font-semibold tracking-wide whitespace-nowrap uppercase ${
        tone === 'dark' ? 'border-slate-700 text-slate-400' : 'border-line bg-canvas text-subtle'
      }`}
    >
      <span className="size-1.5 rounded-full bg-current opacity-70" aria-hidden="true" />
      {label}
    </span>
  )
}
