import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'

interface AppLinkProps {
  to: string
  fullPageLoad?: boolean
  className?: string
  children: ReactNode
}

/** Client-side link for React routes; a plain <a> for paths served by another app on this origin. */
export function AppLink({ to, fullPageLoad = false, className, children }: AppLinkProps) {
  if (fullPageLoad) {
    return (
      <a href={to} className={className}>
        {children}
      </a>
    )
  }
  return (
    <Link to={to} className={className}>
      {children}
    </Link>
  )
}
