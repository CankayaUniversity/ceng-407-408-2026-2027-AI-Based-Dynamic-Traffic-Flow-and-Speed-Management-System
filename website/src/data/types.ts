/**
 * Copy fragments that need inline emphasis without embedding JSX in data files.
 * A plain string renders as regular text.
 */
export type RichSegment = string | { text: string; strong?: boolean; mono?: boolean }

export type RichText = RichSegment[]

export interface SectionCopy {
  eyebrow?: string
  title: string
  description?: string
}

export interface LinkAction {
  label: string
  to: string
  /** Target is served outside the React app (e.g. /simulation/): use a full page load. */
  fullPageLoad?: boolean
}
