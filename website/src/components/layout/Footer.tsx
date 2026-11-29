import { BookOpen } from 'lucide-react'
import { Link } from 'react-router-dom'
import { isConfiguredUrl, navItems, siteConfig } from '../../data/siteConfig'
import { GithubIcon } from '../BrandIcons'
import { ConfigurableLink, PendingBadge } from '../ConfigurableLink'
import { Container } from '../Container'
import { Logo } from './Logo'

const resourceLinks = [
  { label: 'GitHub Repository', href: siteConfig.githubUrl, icon: GithubIcon },
  { label: 'GitHub Wiki', href: siteConfig.githubWikiUrl, icon: BookOpen },
]

export function Footer() {
  return (
    <footer className="border-t border-line bg-white">
      <Container className="grid gap-10 py-12 sm:grid-cols-2 lg:grid-cols-[1.6fr_1fr_1.2fr_1.2fr]">
        <div className="max-w-sm">
          <Logo />
          <p className="mt-4 text-sm leading-relaxed text-muted">{siteConfig.title}.</p>
        </div>

        <div>
          <h2 className="font-mono text-xs font-semibold tracking-[0.14em] text-subtle uppercase">Quick routes</h2>
          <ul className="mt-4 space-y-2.5">
            {navItems.map((item) => (
              <li key={item.to}>
                {item.documentNavigation ? (
                  <a href={item.to} className="text-sm font-medium text-ink transition-colors hover:text-brand">
                    {item.label}
                  </a>
                ) : (
                  <Link to={item.to} className="text-sm font-medium text-ink transition-colors hover:text-brand">
                    {item.label}
                  </Link>
                )}
              </li>
            ))}
          </ul>
        </div>

        <div>
          <h2 className="font-mono text-xs font-semibold tracking-[0.14em] text-subtle uppercase">Resources</h2>
          <ul className="mt-4 space-y-2.5">
            {resourceLinks.map(({ label, href, icon: Icon }) => (
              <li key={label} className="flex flex-wrap items-center gap-2">
                <ConfigurableLink
                  href={href}
                  className="inline-flex items-center gap-2 text-sm font-medium transition-colors"
                  linkClassName="text-ink hover:text-brand"
                  pendingClassName="text-subtle"
                >
                  <Icon className="size-4" aria-hidden="true" />
                  {label}
                </ConfigurableLink>
                {!isConfiguredUrl(href) && <PendingBadge />}
              </li>
            ))}
          </ul>
        </div>

        <div>
          <h2 className="font-mono text-xs font-semibold tracking-[0.14em] text-subtle uppercase">Institution</h2>
          <address className="mt-4 space-y-1 text-sm leading-relaxed text-muted not-italic">
            <p className="font-semibold text-ink">{siteConfig.institution}</p>
            <p>{siteConfig.department}</p>
            <p className="font-mono text-xs text-subtle">
              {siteConfig.courses} · {siteConfig.year}
            </p>
          </address>
        </div>
      </Container>

      <div className="border-t border-line">
        <Container className="flex flex-col gap-2 py-5 text-xs text-subtle sm:flex-row sm:items-center sm:justify-between">
          <p>
            © {siteConfig.year} {siteConfig.institution} · {siteConfig.department}. Graduation project ({siteConfig.courses}).
          </p>
          <p className="font-mono">Academic, non-commercial project</p>
        </Container>
      </div>
    </footer>
  )
}
