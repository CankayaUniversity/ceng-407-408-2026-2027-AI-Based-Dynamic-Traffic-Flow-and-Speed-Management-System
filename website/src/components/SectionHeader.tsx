import type { ReactNode } from 'react'

interface SectionHeaderProps {
  eyebrow?: string
  title: string
  description?: ReactNode
  align?: 'left' | 'center'
  tone?: 'light' | 'dark'
  as?: 'h1' | 'h2' | 'h3'
  id?: string
  action?: ReactNode
  className?: string
}

export function SectionHeader({
  eyebrow,
  title,
  description,
  align = 'left',
  tone = 'light',
  as: Heading = 'h2',
  id,
  action,
  className = '',
}: SectionHeaderProps) {
  const centered = align === 'center'
  const dark = tone === 'dark'

  return (
    <div
      className={`flex flex-col gap-6 ${
        centered ? 'items-center text-center' : 'md:flex-row md:items-end md:justify-between'
      } ${className}`}
    >
      <div className={`max-w-3xl ${centered ? 'mx-auto' : ''}`}>
        {eyebrow && (
          <p
            className={`mb-3 font-mono text-xs font-semibold tracking-[0.14em] uppercase ${
              dark ? 'text-sky-300' : 'text-brand'
            }`}
          >
            {eyebrow}
          </p>
        )}
        <Heading
          id={id}
          className={`text-2xl font-bold tracking-tight text-balance sm:text-3xl ${
            Heading === 'h1' ? 'sm:text-4xl lg:text-[2.75rem] lg:leading-[1.1]' : ''
          } ${dark ? 'text-white' : 'text-ink'}`}
        >
          {title}
        </Heading>
        {description && (
          <div className={`mt-4 text-base leading-relaxed text-pretty ${dark ? 'text-slate-300' : 'text-muted'}`}>
            {description}
          </div>
        )}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  )
}
