import { useEffect } from 'react'
import { siteConfig } from '../../data/siteConfig'

export function DocumentTitle({ title }: { title?: string }) {
  const fullTitle = title
    ? `${title} · ${siteConfig.shortTitle}`
    : `${siteConfig.shortTitle} · ${siteConfig.fullName}`

  useEffect(() => {
    document.title = fullTitle
  }, [fullTitle])

  return null
}
