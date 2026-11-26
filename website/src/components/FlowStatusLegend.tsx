import { flowStatusMeta, flowStatusOrder, type FlowStatus } from '../data/corridorData'

export function StatusSwatch({ status, className = 'size-3' }: { status: FlowStatus; className?: string }) {
  const meta = flowStatusMeta[status]
  return (
    <span
      className={`inline-block shrink-0 rounded-[3px] ${className}`}
      style={{ backgroundColor: meta.color, backgroundImage: meta.pattern }}
      aria-hidden="true"
    />
  )
}

export function StatusPill({ status, tone = 'dark' }: { status: FlowStatus; tone?: 'light' | 'dark' }) {
  const meta = flowStatusMeta[status]
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${
        tone === 'dark' ? 'border-white/10 bg-white/5 text-white' : 'border-line bg-surface text-ink'
      }`}
    >
      <StatusSwatch status={status} className="size-2.5" />
      {meta.label}
    </span>
  )
}

interface FlowStatusLegendProps {
  tone?: 'light' | 'dark'
  className?: string
}

/** NFR-22: colour is always paired with a text label, a range and a texture pattern. */
export function FlowStatusLegend({ tone = 'dark', className = '' }: FlowStatusLegendProps) {
  const dark = tone === 'dark'
  return (
    <ul
      className={`flex flex-wrap items-center gap-x-5 gap-y-2 text-xs ${dark ? 'text-slate-300' : 'text-muted'} ${className}`}
      aria-label="Traffic status legend"
    >
      {flowStatusOrder.map((status) => {
        const meta = flowStatusMeta[status]
        return (
          <li key={status} className="flex items-center gap-2">
            <StatusSwatch status={status} className="h-3 w-5" />
            <span className={`font-semibold ${dark ? 'text-white' : 'text-ink'}`}>{meta.label}</span>
            <span className="font-mono">{meta.range}</span>
          </li>
        )
      })}
    </ul>
  )
}
