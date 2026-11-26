import { useEffect, useRef, type MouseEvent } from 'react'
import { projectSections } from '../../data/projectContent'
import { useActiveSection } from '../../hooks/useActiveSection'
import { Container } from '../Container'

const sectionIds = projectSections.map((section) => section.id)

export function ProjectSubnav() {
  const active = useActiveSection(sectionIds)
  const listRef = useRef<HTMLUListElement>(null)

  useEffect(() => {
    const list = listRef.current
    const item = list?.querySelector<HTMLElement>(`[data-section="${active}"]`)
    if (!list || !item || list.scrollWidth <= list.clientWidth) return
    const left = item.offsetLeft - (list.clientWidth - item.offsetWidth) / 2
    list.scrollTo({ left, behavior: 'smooth' })
  }, [active])

  const jumpTo = (event: MouseEvent<HTMLAnchorElement>, id: string) => {
    const target = document.getElementById(id)
    if (!target) return
    event.preventDefault()
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    target.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'start' })
    // Update the hash for shareable deep links without a router navigation,
    // which would otherwise jump instantly and cancel the smooth scroll.
    window.history.replaceState(window.history.state, '', `#${id}`)
  }

  return (
    <nav aria-label="Project sections" className="sticky top-16 z-30 border-b border-line bg-canvas/95 backdrop-blur-md">
      <Container>
        <ul ref={listRef} className="relative -mx-1 flex gap-1 overflow-x-auto py-2.5 [scrollbar-width:none]">
          {projectSections.map((section, index) => {
            const isActive = active === section.id
            return (
              <li key={section.id} className="shrink-0">
                <a
                  href={`#${section.id}`}
                  data-section={section.id}
                  onClick={(event) => jumpTo(event, section.id)}
                  aria-current={isActive ? 'location' : undefined}
                  className={`inline-flex items-center gap-2 rounded-lg px-3 py-1.5 text-sm font-semibold whitespace-nowrap transition-colors ${
                    isActive ? 'bg-ink text-white' : 'text-muted hover:bg-white hover:text-ink'
                  }`}
                >
                  <span className={`font-mono text-[0.68rem] ${isActive ? 'text-sky-300' : 'text-subtle'}`}>
                    {String(index + 1).padStart(2, '0')}
                  </span>
                  {section.label}
                </a>
              </li>
            )
          })}
        </ul>
      </Container>
    </nav>
  )
}
