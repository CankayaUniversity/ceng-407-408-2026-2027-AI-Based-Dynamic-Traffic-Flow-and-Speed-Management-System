import { Mail } from 'lucide-react'
import type { ComponentType, SVGProps } from 'react'
import type { ProfileLinks as ProfileLinksData } from '../data/teamData'
import { GithubIcon, LinkedinIcon } from './BrandIcons'
import { ConfigurableLink } from './ConfigurableLink'

type IconComponent = ComponentType<SVGProps<SVGSVGElement>>

const linkMeta: { key: keyof ProfileLinksData; label: string; icon: IconComponent }[] = [
  { key: 'github', label: 'GitHub', icon: GithubIcon },
  { key: 'linkedin', label: 'LinkedIn', icon: LinkedinIcon },
  { key: 'email', label: 'Email', icon: Mail },
]

function toHref(key: keyof ProfileLinksData, value: string): string {
  const trimmed = value.trim()
  if (key === 'email' && trimmed && !trimmed.startsWith('mailto:')) return `mailto:${trimmed}`
  return trimmed
}

interface ProfileLinksProps {
  name: string
  links: ProfileLinksData
}

export function ProfileLinks({ name, links }: ProfileLinksProps) {
  return (
    <ul className="flex items-center gap-1.5" aria-label={`${name} profile links`}>
      {linkMeta.map(({ key, label, icon: Icon }) => (
        <li key={key}>
          <ConfigurableLink
            href={toHref(key, links[key])}
            ariaLabel={`${name} on ${label}`}
            pendingLabel={`${label} link not added yet`}
            className="flex size-8 items-center justify-center rounded-lg border border-line transition-colors"
            linkClassName="bg-white text-muted hover:border-slate-300 hover:text-ink"
            pendingClassName="bg-canvas text-slate-300"
          >
            <Icon className="size-3.5" aria-hidden="true" />
          </ConfigurableLink>
        </li>
      ))}
    </ul>
  )
}
