import { MousePointerClick, TriangleAlert } from 'lucide-react'
import { useRef, useState, type KeyboardEvent } from 'react'
import {
  corridor,
  flowStatusMeta,
  getFlowStatus,
  LEGAL_LIMIT_KMH,
  segments,
  SHOCK_WAVE_DROP_KMH,
  type CorridorSegment,
} from '../data/corridorData'
import { FlowStatusLegend, StatusPill } from './FlowStatusLegend'

const KM_TICKS = [0, 1, 2, 3, 4, 5, 6, 7, 8]
const MINUS = '\u2212'

const pct = (km: number) => `${(km / corridor.lengthKm) * 100}%`
const midKm = (segment: CorridorSegment) => (segment.startKm + segment.endKm) / 2
const containsIncident = (segment: CorridorSegment) =>
  corridor.incident.km >= segment.startKm && corridor.incident.km < segment.endKm

export function LimitSign({ value, className = 'size-8 text-[0.7rem]' }: { value: number; className?: string }) {
  return (
    <span
      className={`flex shrink-0 items-center justify-center rounded-full border-[3px] border-flow-congested bg-white font-mono leading-none font-bold text-ink tabular-nums shadow-sm shadow-black/30 ${className}`}
    >
      {value}
    </span>
  )
}

interface CorridorDiagramProps {
  defaultSegmentId?: string
  className?: string
}

export function CorridorDiagram({ defaultSegmentId = 'S11', className = '' }: CorridorDiagramProps) {
  const [selectedId, setSelectedId] = useState(defaultSegmentId)
  const [previewId, setPreviewId] = useState<string | null>(null)
  const buttonsRef = useRef<(HTMLButtonElement | null)[]>([])

  const activeId = previewId ?? selectedId
  const activeIndex = Math.max(
    0,
    segments.findIndex((segment) => segment.id === activeId),
  )
  const active = segments[activeIndex]
  const upstream = activeIndex > 0 ? segments[activeIndex - 1] : undefined

  const handleKeyDown = (event: KeyboardEvent<HTMLButtonElement>, index: number) => {
    const last = segments.length - 1
    const targets: Record<string, number> = {
      ArrowRight: Math.min(index + 1, last),
      ArrowLeft: Math.max(index - 1, 0),
      Home: 0,
      End: last,
    }
    const next = targets[event.key]
    if (next === undefined) return
    event.preventDefault()
    setSelectedId(segments[next].id)
    buttonsRef.current[next]?.focus()
  }

  return (
    <div
      className={`overflow-hidden rounded-2xl border border-panel-line bg-panel-raised shadow-2xl shadow-black/40 ${className}`}
    >
      <div className="flex flex-col gap-3 border-b border-panel-line px-5 py-4 sm:px-6 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <p className="text-sm font-semibold text-white">
            {corridor.name} · {corridor.direction}
          </p>
          <p className="mt-0.5 font-mono text-xs text-slate-400">
            {corridor.origin} → {corridor.destination} · {corridor.lengthKm} km · {corridor.segmentCount} segments
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-white/5 px-2.5 py-1 font-mono text-[0.68rem] font-medium text-slate-300">
            <TriangleAlert className="size-3.5 text-flow-unstable" aria-hidden="true" />
            Peak Incident · min {corridor.incident.startMin}–{corridor.incident.endMin}
          </span>
          <span className="rounded-full border border-dashed border-slate-600 px-2.5 py-1 font-mono text-[0.68rem] font-medium tracking-wide text-slate-400 uppercase">
            Illustrative snapshot
          </span>
        </div>
      </div>

      <div className="grid xl:grid-cols-[minmax(0,1fr)_18rem]">
        <div className="min-w-0 px-1 pt-5 pb-4 sm:px-2">
          <div className="overflow-x-auto pb-2 [scrollbar-color:#334155_transparent] [scrollbar-width:thin]">
            <div className="relative min-w-[700px] px-6">
              {/* Incident marker, gantry signs and road */}
              <div className="relative">
                <div
                  className="pointer-events-none absolute top-7 bottom-0 z-[5] border-l border-dashed border-white/60"
                  style={{ left: pct(corridor.incident.km) }}
                  aria-hidden="true"
                />
                <div className="relative h-9">
                  <span
                    className="absolute top-0 inline-flex -translate-x-1/2 items-center gap-1.5 rounded-md bg-white px-2 py-1 font-mono text-[0.68rem] font-semibold whitespace-nowrap text-ink shadow"
                    style={{ left: pct(corridor.incident.km) }}
                  >
                    <TriangleAlert className="size-3.5 text-flow-congested" aria-hidden="true" />
                    Incident · km {corridor.incident.km}
                  </span>
                </div>

                <div className="relative z-10 h-11" aria-hidden="true">
                  {segments.map((segment) => (
                    <span
                      key={segment.id}
                      className="absolute top-1 -translate-x-1/2"
                      style={{ left: pct(midKm(segment)) }}
                    >
                      <LimitSign value={segment.limitKmh} />
                    </span>
                  ))}
                </div>

                <div className="relative h-12" role="group" aria-label="Corridor segments S01 to S14">
                  {segments.map((segment, index) => {
                    const meta = flowStatusMeta[getFlowStatus(segment.speedKmh)]
                    const isSelected = segment.id === selectedId
                    const isActive = segment.id === activeId
                    return (
                      <button
                        key={segment.id}
                        ref={(element) => {
                          buttonsRef.current[index] = element
                        }}
                        type="button"
                        aria-pressed={isSelected}
                        aria-label={`${segment.id}, km ${segment.startKm.toFixed(2)} to ${segment.endKm.toFixed(2)}, ${meta.label}, ${segment.speedKmh} km/h, limit ${segment.limitKmh} km/h`}
                        onClick={() => setSelectedId(segment.id)}
                        onMouseEnter={() => setPreviewId(segment.id)}
                        onMouseLeave={() => setPreviewId(null)}
                        onFocus={() => setPreviewId(segment.id)}
                        onBlur={() => setPreviewId(null)}
                        onKeyDown={(event) => handleKeyDown(event, index)}
                        className={`group absolute inset-y-0 cursor-pointer px-px focus-visible:outline-none ${
                          isSelected ? 'z-10' : ''
                        }`}
                        style={{ left: pct(segment.startKm), width: pct(segment.endKm - segment.startKm) }}
                      >
                        <span
                          className={`block h-full rounded-[5px] transition duration-150 group-focus-visible:ring-2 group-focus-visible:ring-sky-300 ${
                            isSelected
                              ? 'ring-2 ring-white ring-offset-2 ring-offset-panel-raised'
                              : isActive
                                ? 'brightness-115'
                                : 'opacity-90 hover:opacity-100'
                          }`}
                          style={{ backgroundColor: meta.color, backgroundImage: meta.pattern }}
                        />
                      </button>
                    )
                  })}
                  <div
                    className="pointer-events-none absolute inset-x-0 top-1/2 z-[6] border-t border-dashed border-white/35"
                    aria-hidden="true"
                  />
                  <span
                    className="pointer-events-none absolute top-1/2 z-20 flex size-6 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full bg-white shadow"
                    style={{ left: pct(corridor.incident.km) }}
                    aria-hidden="true"
                  >
                    <TriangleAlert className="size-3.5 text-flow-congested" />
                  </span>
                </div>
              </div>

              {/* Segment IDs and illustrative speeds */}
              <div className="relative h-11" aria-hidden="true">
                {segments.map((segment) => {
                  const isActive = segment.id === activeId
                  return (
                    <span
                      key={segment.id}
                      className="absolute top-2 flex -translate-x-1/2 flex-col items-center font-mono leading-tight"
                      style={{ left: pct(midKm(segment)) }}
                    >
                      <span className={`text-[0.68rem] font-semibold ${isActive ? 'text-white' : 'text-slate-400'}`}>
                        {segment.id}
                      </span>
                      <span className={`text-[0.65rem] ${isActive ? 'text-slate-200' : 'text-slate-500'}`}>
                        {segment.speedKmh}
                      </span>
                    </span>
                  )
                })}
              </div>

              {/* Kilometre axis */}
              <div className="relative h-7 border-t border-slate-700" aria-hidden="true">
                {[...KM_TICKS, corridor.lengthKm].map((km) => (
                  <span
                    key={km}
                    className="absolute top-0 flex -translate-x-1/2 flex-col items-center"
                    style={{ left: pct(km) }}
                  >
                    <span className="h-1.5 w-px bg-slate-600" />
                    <span className="mt-1 font-mono text-[0.65rem] text-slate-500">{km}</span>
                  </span>
                ))}
              </div>
              <div className="flex justify-between font-mono text-[0.68rem] text-slate-400">
                <span>{corridor.origin} · km 0</span>
                <span>speed in km/h · km markers</span>
                <span>km {corridor.lengthKm} · {corridor.destination}</span>
              </div>
            </div>
          </div>
          <p className="mt-2 flex items-center gap-1.5 px-5 text-xs text-slate-500 md:hidden">
            <MousePointerClick className="size-3.5" aria-hidden="true" />
            Swipe sideways to see all 14 segments, tap one to inspect it.
          </p>
        </div>

        <SegmentInspector segment={active} upstream={upstream} />
      </div>

      <div className="flex flex-col gap-3 border-t border-panel-line px-5 py-4 sm:px-6 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
          <FlowStatusLegend tone="dark" />
          <span className="flex items-center gap-2 text-xs text-slate-300">
            <LimitSign value={70} className="size-6 border-2 text-[0.58rem]" />
            Posted limit (km/h)
          </span>
          <span className="flex items-center gap-2 text-xs text-slate-300">
            <span className="flex size-5 items-center justify-center rounded-full bg-white">
              <TriangleAlert className="size-3 text-flow-congested" aria-hidden="true" />
            </span>
            Incident zone
          </span>
        </div>
        <p className="text-xs text-slate-500">Static illustration, not simulation output.</p>
      </div>
    </div>
  )
}

interface SegmentInspectorProps {
  segment: CorridorSegment
  upstream?: CorridorSegment
}

function SegmentInspector({ segment, upstream }: SegmentInspectorProps) {
  const status = getFlowStatus(segment.speedKmh)
  const drop = upstream ? upstream.speedKmh - segment.speedKmh : null
  const isShockFront = drop !== null && drop > SHOCK_WAVE_DROP_KMH
  const vslActive = segment.limitKmh < LEGAL_LIMIT_KMH
  const length = segment.endKm - segment.startKm

  let deltaLabel = '—'
  if (drop !== null) deltaLabel = drop > 0 ? `${MINUS}${drop}` : drop < 0 ? `+${-drop}` : '0'

  return (
    <aside
      className="border-t border-panel-line bg-black/15 px-5 py-5 sm:px-6 xl:border-t-0 xl:border-l"
      aria-live="polite"
      aria-label="Segment inspector"
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="font-mono text-[0.65rem] font-semibold tracking-[0.14em] text-slate-500 uppercase">Segment</p>
          <p className="mt-1 font-mono text-3xl font-bold text-white">{segment.id}</p>
          <p className="mt-1 font-mono text-xs text-slate-400">
            km {segment.startKm.toFixed(2)}–{segment.endKm.toFixed(2)} · {length.toFixed(2)} km
          </p>
        </div>
        <StatusPill status={status} />
      </div>

      <dl className="mt-5 grid grid-cols-2 gap-x-4 gap-y-4 sm:grid-cols-4 xl:grid-cols-2">
        <div>
          <dt className="text-xs text-slate-400">Mean speed</dt>
          <dd className="mt-1 font-mono text-lg font-semibold text-white">
            {segment.speedKmh}
            <span className="ml-1 text-xs font-normal text-slate-400">km/h</span>
          </dd>
        </div>
        <div>
          <dt className="text-xs text-slate-400">Posted limit</dt>
          <dd className="mt-1 flex items-center gap-2">
            <LimitSign value={segment.limitKmh} className="size-7 text-[0.62rem]" />
            <span className="text-xs text-slate-400">{vslActive ? 'VSL active' : 'Legal limit'}</span>
          </dd>
        </div>
        <div>
          <dt className="text-xs text-slate-400">Δv vs upstream</dt>
          <dd className="mt-1 font-mono text-lg font-semibold text-white">
            {deltaLabel}
            {drop !== null && <span className="ml-1 text-xs font-normal text-slate-400">km/h</span>}
          </dd>
        </div>
        <div>
          <dt className="text-xs text-slate-400">Risk · 15 min</dt>
          <dd className="mt-1">
            <span className="font-mono text-lg font-semibold text-white">{segment.risk15.toFixed(2)}</span>
            <span className="mt-1.5 block h-1.5 overflow-hidden rounded-full bg-slate-700">
              <span className="block h-full rounded-full bg-slate-200" style={{ width: `${segment.risk15 * 100}%` }} />
            </span>
          </dd>
        </div>
      </dl>

      {(isShockFront || containsIncident(segment)) && (
        <div className="mt-4 flex flex-wrap gap-2">
          {isShockFront && (
            <span className="rounded-md border border-flow-unstable/40 bg-flow-unstable/10 px-2 py-1 font-mono text-[0.68rem] font-semibold text-amber-200">
              Shock-wave trigger · Δv &gt; {SHOCK_WAVE_DROP_KMH} km/h
            </span>
          )}
          {containsIncident(segment) && (
            <span className="rounded-md border border-white/15 bg-white/5 px-2 py-1 font-mono text-[0.68rem] font-semibold text-slate-200">
              {corridor.incident.lanes}
            </span>
          )}
        </div>
      )}

      {segment.note && <p className="mt-4 text-sm leading-relaxed text-slate-300">{segment.note}</p>}
      <p className="mt-4 text-[0.7rem] text-slate-500">Hover or select a segment, or use the ← → keys.</p>
    </aside>
  )
}
