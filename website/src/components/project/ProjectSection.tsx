import type { ReactNode } from 'react'
import { Container } from '../Container'

interface ProjectSectionProps {
  id: string
  tone?: 'white' | 'canvas'
  children: ReactNode
}

export function ProjectSection({ id, tone = 'canvas', children }: ProjectSectionProps) {
  return (
    <section
      id={id}
      className={`scroll-mt-32 border-t border-line py-16 first-of-type:border-t-0 sm:py-20 ${
        tone === 'white' ? 'bg-white' : 'bg-canvas'
      }`}
    >
      <Container>{children}</Container>
    </section>
  )
}

export function SubHeading({ children, className = '' }: { children: ReactNode; className?: string }) {
  return (
    <h3 className={`font-mono text-xs font-semibold tracking-[0.14em] text-subtle uppercase ${className}`}>{children}</h3>
  )
}

export function Chip({ children, tone = 'light' }: { children: ReactNode; tone?: 'light' | 'brand' | 'dark' }) {
  const styles = {
    light: 'border-line bg-canvas text-ink',
    brand: 'border-brand/20 bg-brand-soft text-brand-strong',
    dark: 'border-white/10 bg-white/5 text-slate-200',
  }[tone]
  return (
    <span className={`inline-flex items-center rounded-md border px-2 py-0.5 font-mono text-xs font-medium ${styles}`}>
      {children}
    </span>
  )
}
