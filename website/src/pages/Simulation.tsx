import { ArrowUpRight, Check, CirclePlay, Info, Plug } from 'lucide-react'
import type { ReactNode } from 'react'
import { Container } from '../components/Container'
import { DocumentTitle } from '../components/layout/DocumentTitle'
import { RichTextView } from '../components/RichTextView'
import { SectionHeader } from '../components/SectionHeader'
import { isConfiguredUrl, siteConfig } from '../data/siteConfig'
import { dashboardViews, portalActions, simulationIntro, simulationStatus, viewsSection } from '../data/simulationContent'

export function Simulation() {
  return (
    <>
      <DocumentTitle title="Simulation" />

      <section className="relative isolate overflow-hidden bg-panel text-white">
        <div className="bg-grid-dark absolute inset-0 -z-10 [mask-image:radial-gradient(ellipse_at_top,black_30%,transparent_75%)]" />
        <Container className="py-14 sm:py-20">
          <div
            role="status"
            className="inline-flex flex-wrap items-center gap-x-3 gap-y-1 rounded-xl border border-flow-unstable/40 bg-flow-unstable/10 px-4 py-2.5 text-sm"
          >
            <span className="relative flex size-2.5" aria-hidden="true">
              <span className="absolute inline-flex size-full animate-ping rounded-full bg-flow-unstable opacity-60" />
              <span className="relative inline-flex size-2.5 rounded-full bg-flow-unstable" />
            </span>
            <span className="font-semibold text-white">{simulationStatus.label}</span>
            <span className="text-slate-400" aria-hidden="true">
              ·
            </span>
            <span className="font-mono text-xs font-semibold text-amber-200">{simulationStatus.state}</span>
          </div>

          <div className="mt-8 max-w-3xl">
            <p className="font-mono text-xs font-semibold tracking-[0.14em] text-sky-300 uppercase">
              {simulationIntro.eyebrow}
            </p>
            <h1 className="mt-3 text-3xl font-extrabold tracking-tight text-balance sm:text-4xl lg:text-5xl">
              {simulationIntro.title}
            </h1>
            <p className="mt-5 text-base leading-relaxed text-slate-300 sm:text-lg">
              <RichTextView
                content={simulationIntro.body}
                monoClassName="rounded bg-white/10 px-1.5 py-0.5 font-mono text-[0.85em] font-semibold text-sky-200"
              />
            </p>
          </div>

          <div className="mt-10 grid max-w-3xl gap-px overflow-hidden rounded-xl border border-white/10 bg-white/10 sm:grid-cols-3">
            {[
              { label: 'Backend', value: 'Python · SUMO' },
              { label: 'Live stream', value: 'SI-4 WebSocket' },
              { label: 'Data access', value: 'CI-1 REST API' },
            ].map((item) => (
              <div key={item.label} className="flex items-center gap-3 bg-panel px-4 py-3">
                <Plug className="size-4 shrink-0 text-slate-500" aria-hidden="true" />
                <div>
                  <p className="text-[0.7rem] text-slate-400">{item.label}</p>
                  <p className="font-mono text-sm font-semibold">{item.value}</p>
                </div>
              </div>
            ))}
          </div>
        </Container>
      </section>

      <section className="py-14 sm:py-20" aria-labelledby="views-heading">
        <Container>
          <SectionHeader {...viewsSection} id="views-heading" />
          <ul className="mt-10 grid gap-5 lg:grid-cols-3">
            {dashboardViews.map((view) => {
              const Icon = view.icon
              return (
                <li key={view.id} className="flex flex-col overflow-hidden rounded-2xl border border-line bg-surface">
                  <ViewPreview id={view.id} />
                  <div className="flex flex-1 flex-col p-6">
                    <div className="flex items-center justify-between gap-3">
                      <div className="flex items-center gap-3">
                        <span className="flex size-9 items-center justify-center rounded-lg bg-brand-soft text-brand">
                          <Icon className="size-4.5" aria-hidden="true" />
                        </span>
                        <h3 className="text-lg font-bold text-ink">{view.name}</h3>
                      </div>
                      <span className="rounded-md border border-line bg-canvas px-1.5 py-0.5 font-mono text-[0.7rem] font-semibold text-muted">
                        {view.refs}
                      </span>
                    </div>
                    <p className="mt-3 text-sm leading-relaxed text-muted">{view.summary}</p>
                    <ul className="mt-4 space-y-2 border-t border-line pt-4">
                      {view.features.map((feature) => (
                        <li key={feature} className="flex items-start gap-2 text-sm text-ink">
                          <Check className="mt-0.5 size-4 shrink-0 text-brand" aria-hidden="true" />
                          {feature}
                        </li>
                      ))}
                    </ul>
                  </div>
                </li>
              )
            })}
          </ul>
        </Container>
      </section>

      <section className="border-t border-line bg-white py-14 sm:py-20" aria-labelledby="portal-heading">
        <Container>
          <SectionHeader title={portalActions.title} description={portalActions.description} id="portal-heading" />
          <div className="mt-8 grid gap-4 md:grid-cols-2">
            <PortalAction
              href={siteConfig.externalDashboardUrl}
              label={portalActions.dashboard.label}
              refLabel={portalActions.dashboard.ref}
              pendingNote={portalActions.dashboard.pendingNote}
              configKey="externalDashboardUrl"
              icon={<ArrowUpRight className="size-4" aria-hidden="true" />}
              primary
            />
            <PortalAction
              href={siteConfig.demoVideoUrl}
              label={portalActions.demo.label}
              refLabel={portalActions.demo.ref}
              pendingNote={portalActions.demo.pendingNote}
              configKey="demoVideoUrl"
              icon={<CirclePlay className="size-4" aria-hidden="true" />}
            />
          </div>
        </Container>
      </section>
    </>
  )
}

interface PortalActionProps {
  href: string
  label: string
  refLabel: string
  pendingNote: string
  configKey: string
  icon: ReactNode
  primary?: boolean
}

function PortalAction({ href, label, refLabel, pendingNote, configKey, icon, primary = false }: PortalActionProps) {
  const ready = isConfiguredUrl(href)
  const base = 'inline-flex w-full items-center justify-center gap-2 rounded-xl px-5 py-3 text-sm font-semibold transition-colors sm:w-auto'
  const enabled = primary
    ? 'bg-ink text-white hover:bg-slate-800'
    : 'border border-line bg-white text-ink hover:border-slate-300 hover:bg-slate-50'

  return (
    <div className="flex flex-col rounded-2xl border border-line bg-canvas/60 p-6">
      <div className="flex items-center justify-between gap-3">
        <p className="font-mono text-[0.68rem] font-semibold tracking-[0.14em] text-subtle uppercase">{refLabel}</p>
        <span
          className={`inline-flex items-center gap-1.5 font-mono text-[0.68rem] font-semibold ${ready ? 'text-brand' : 'text-subtle'}`}
        >
          <span className={`size-1.5 rounded-full ${ready ? 'bg-brand' : 'bg-slate-300'}`} aria-hidden="true" />
          {ready ? 'Available' : 'Not configured'}
        </span>
      </div>
      <div className="mt-5">
        {ready ? (
          <a href={href} target="_blank" rel="noopener noreferrer" className={`${base} ${enabled}`}>
            {label}
            {icon}
          </a>
        ) : (
          <button
            type="button"
            disabled
            aria-describedby={`${configKey}-note`}
            className={`${base} cursor-not-allowed border border-dashed border-slate-300 bg-white text-slate-400`}
          >
            {label}
            {icon}
          </button>
        )}
      </div>
      {!ready && (
        <p id={`${configKey}-note`} className="mt-3 flex items-start gap-2 text-xs leading-relaxed text-subtle">
          <Info className="mt-px size-3.5 shrink-0" aria-hidden="true" />
          <span>
            {pendingNote} Set <code className="font-mono text-ink">siteConfig.{configKey}</code> in{' '}
            <code className="font-mono text-ink">src/data/siteConfig.ts</code> to enable it.
          </span>
        </p>
      )}
    </div>
  )
}

/** Abstract wireframe thumbnails: deliberately schematic, with no data. */
function ViewPreview({ id }: { id: string }) {
  return (
    <div className="relative h-36 overflow-hidden border-b border-line bg-panel p-4" aria-hidden="true">
      <div className="bg-grid-dark absolute inset-0" />
      <div className="relative flex h-full flex-col gap-2">
        {id === 'live' && (
          <>
            <div className="flex gap-1">
              {Array.from({ length: 14 }, (_, index) => (
                <span key={index} className="h-3 flex-1 rounded-sm bg-slate-600/70" />
              ))}
            </div>
            <div className="flex flex-1 gap-2">
              <div className="flex flex-1 flex-col justify-end gap-1 rounded-md border border-white/5 bg-white/[0.03] p-2">
                <span className="h-1.5 w-3/4 rounded bg-slate-600/70" />
                <span className="h-1.5 w-1/2 rounded bg-slate-700" />
              </div>
              <div className="flex w-1/3 flex-col gap-1.5 rounded-md border border-white/5 bg-white/[0.03] p-2">
                <span className="h-1.5 w-full rounded bg-slate-600/70" />
                <span className="h-1.5 w-4/5 rounded bg-slate-700" />
                <span className="mt-auto flex gap-1">
                  <span className="h-2.5 flex-1 rounded-sm bg-slate-600/70" />
                  <span className="h-2.5 flex-1 rounded-sm bg-slate-700" />
                  <span className="h-2.5 flex-1 rounded-sm bg-slate-700" />
                </span>
              </div>
            </div>
          </>
        )}
        {id === 'replay' && (
          <>
            <div className="grid flex-1 grid-cols-14 grid-rows-5 gap-0.5">
              {Array.from({ length: 70 }, (_, index) => (
                <span
                  key={index}
                  className="rounded-[2px] bg-slate-500"
                  style={{ opacity: 0.18 + ((index * 7) % 11) / 30 }}
                />
              ))}
            </div>
            <div className="flex items-center gap-2">
              <span className="size-2.5 rounded-full bg-slate-500" />
              <span className="relative h-1 flex-1 rounded-full bg-slate-700">
                <span className="absolute inset-y-0 left-0 w-2/5 rounded-full bg-slate-500" />
              </span>
            </div>
          </>
        )}
        {id === 'compare' && (
          <div className="flex flex-1 items-end gap-3 px-1">
            {[
              [70, 52],
              [64, 40],
              [80, 58],
              [56, 34],
              [74, 46],
            ].map(([a, b], index) => (
              <div key={index} className="flex h-full flex-1 items-end gap-1">
                <span className="flex-1 rounded-t-sm bg-slate-600/80" style={{ height: `${a}%` }} />
                <span className="flex-1 rounded-t-sm bg-slate-500/50" style={{ height: `${b}%` }} />
              </div>
            ))}
          </div>
        )}
        <span className="absolute right-0 bottom-0 rounded border border-white/10 bg-panel/80 px-1.5 py-0.5 font-mono text-[0.6rem] font-semibold tracking-wide text-slate-400 uppercase">
          Wireframe
        </span>
      </div>
    </div>
  )
}
