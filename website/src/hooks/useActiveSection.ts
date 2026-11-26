import { useEffect, useState } from 'react'

/** Returns the id of the last section whose top edge has scrolled past `offset` px. */
export function useActiveSection(ids: readonly string[], offset = 144): string {
  const [active, setActive] = useState(ids[0] ?? '')

  useEffect(() => {
    const elements = ids
      .map((id) => document.getElementById(id))
      .filter((element): element is HTMLElement => element !== null)
    if (elements.length === 0) return

    let frame = 0
    const update = () => {
      frame = 0
      let current = elements[0].id
      for (const element of elements) {
        if (element.getBoundingClientRect().top - offset <= 0) current = element.id
      }
      const atBottom = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4
      if (atBottom) current = elements[elements.length - 1].id
      setActive(current)
    }
    const schedule = () => {
      if (frame === 0) frame = window.requestAnimationFrame(update)
    }

    update()
    window.addEventListener('scroll', schedule, { passive: true })
    window.addEventListener('resize', schedule)
    return () => {
      window.removeEventListener('scroll', schedule)
      window.removeEventListener('resize', schedule)
      if (frame !== 0) window.cancelAnimationFrame(frame)
    }
  }, [ids, offset])

  return active
}
