import { ChevronDown, Lock } from 'lucide-react'
import {
  operatingModes,
  safetyFilterRange,
  safetyRules,
  SPEED_LIMITS,
  type OperatingModeId,
} from '../../data/corridorData'
import { safetyIntro } from '../../data/projectContent'
import { LimitSign } from '../CorridorDiagram'
import { SectionHeader } from '../SectionHeader'
import { ProjectSection, SubHeading } from './ProjectSection'

const modeAccent: Record<OperatingModeId, string> = {
  override: 'bg-ink text-white',
  safe: 'bg-slate-700 text-white',
  fallback: 'bg-slate-500 text-white',
  normal: 'bg-brand text-white',
}

export function SafetySection() {
  return (
    <ProjectSection id="safety" tone="white">
      <SectionHeader {...safetyIntro} />

      <div className="mt-10 grid gap-10 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] lg:gap-12">
        <div>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <SubHeading>Operating modes · precedence</SubHeading>
            <p className="font-mono text-xs font-semibold text-ink">
              {operatingModes.map((mode) => mode.name).join(' > ')}
            </p>
          </div>
          <ol className="mt-4 space-y-0">
            {operatingModes.map((mode, index) => (
              <li key={mode.id}>
                <article className="flex gap-4 rounded-2xl border border-line bg-canvas/60 p-5">
                  <div className="flex flex-col items-center">
                    <span
                      className={`flex size-10 items-center justify-center rounded-xl font-mono text-sm font-bold ${modeAccent[mode.id]}`}
                      aria-hidden="true"
                    >
                      {mode.precedence}
                    </span>
                  </div>
                  <div className="min-w-0">
                    <h4 className="flex flex-wrap items-center gap-2 text-base font-bold text-ink">
                      {mode.name}
                      {index === 0 && (
                        <span className="font-mono text-[0.68rem] font-medium text-subtle">Highest precedence</span>
                      )}
                      {index === operatingModes.length - 1 && (
                        <span className="font-mono text-[0.68rem] font-medium text-subtle">Default mode</span>
                      )}
                    </h4>
                    <dl className="mt-2 space-y-2 text-sm leading-relaxed">
                      <div>
                        <dt className="inline font-semibold text-ink">Trigger · </dt>
                        <dd className="inline text-muted">{mode.trigger}</dd>
                      </div>
                      <div>
                        <dt className="inline font-semibold text-ink">Behaviour · </dt>
                        <dd className="inline text-muted">{mode.behaviour}</dd>
                      </div>
                    </dl>
                  </div>
                </article>
                {index < operatingModes.length - 1 && (
                  <div className="flex h-6 items-center pl-[1.85rem]" aria-hidden="true">
                    <ChevronDown className="size-4 text-slate-400" />
                  </div>
                )}
              </li>
            ))}
          </ol>
        </div>

        <div>
          <div className="overflow-hidden rounded-2xl border border-panel-line bg-panel text-white">
            <div className="flex items-center justify-between gap-3 border-b border-panel-line px-6 py-5">
              <div className="flex items-center gap-3">
                <span className="flex size-10 items-center justify-center rounded-xl bg-white/10 text-sky-300">
                  <Lock className="size-5" aria-hidden="true" />
                </span>
                <div>
                  <h3 className="text-lg font-bold">Mandatory safety filter</h3>
                  <p className="font-mono text-xs text-slate-400">{safetyFilterRange} · applied to every proposal</p>
                </div>
              </div>
            </div>

            <div className="border-b border-panel-line px-6 py-5">
              <p className="text-xs text-slate-400">Allowed discrete limits (km/h)</p>
              <div className="mt-3 flex items-center gap-3">
                {SPEED_LIMITS.map((limit) => (
                  <LimitSign key={limit} value={limit} className="size-11 text-sm" />
                ))}
                <span className="ml-1 font-mono text-xs text-slate-400">82 = legal ceiling</span>
              </div>
            </div>

            <ol className="divide-y divide-panel-line">
              {safetyRules.map((rule, index) => (
                <li key={rule.title} className="flex gap-4 px-6 py-4">
                  <span className="mt-0.5 font-mono text-xs font-semibold text-sky-300">
                    {String(index + 1).padStart(2, '0')}
                  </span>
                  <div className="min-w-0 flex-1">
                    <p className="flex flex-wrap items-center gap-2 text-sm font-semibold">
                      {rule.title}
                      {rule.ref && (
                        <span className="rounded border border-white/10 px-1.5 py-px font-mono text-[0.65rem] font-medium text-slate-400">
                          {rule.ref}
                        </span>
                      )}
                    </p>
                    <p className="mt-1 text-sm leading-relaxed text-slate-400">{rule.description}</p>
                  </div>
                </li>
              ))}
            </ol>
          </div>
        </div>
      </div>
    </ProjectSection>
  )
}
