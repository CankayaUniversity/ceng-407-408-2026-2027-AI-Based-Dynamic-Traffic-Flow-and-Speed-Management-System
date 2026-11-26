import { Car, CarFront, Truck } from 'lucide-react'
import { driverProfiles, truckFlow } from '../../data/corridorData'
import { evaluationMatrix, kaosRatios, formatKaos } from '../../data/metricsData'
import { evaluationIntro } from '../../data/projectContent'
import { SectionHeader } from '../SectionHeader'
import { Chip, ProjectSection, SubHeading } from './ProjectSection'

const profileIcon = { compliant: Car, impatient: CarFront } as const

export function EvaluationSection() {
  return (
    <ProjectSection id="evaluation">
      <SectionHeader {...evaluationIntro} />

      <div className="mt-10 grid gap-5 lg:grid-cols-[minmax(0,1.05fr)_minmax(0,1fr)]">
        <div className="rounded-2xl border border-line bg-surface p-6">
          <SubHeading>Driver profiles</SubHeading>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            {driverProfiles.map((profile) => {
              const Icon = profileIcon[profile.id]
              return (
                <article key={profile.id} className="flex flex-col rounded-xl border border-line bg-canvas/60 p-5">
                  <div className="flex items-center gap-3">
                    <span className="flex size-9 items-center justify-center rounded-lg bg-panel text-sky-300">
                      <Icon className="size-4.5" aria-hidden="true" />
                    </span>
                    <h3 className="text-base font-bold text-ink">{profile.name}</h3>
                  </div>
                  <p className="mt-2 text-sm leading-relaxed text-muted">{profile.summary}</p>
                  <dl className="mt-4 divide-y divide-line rounded-lg border border-line bg-white">
                    {profile.params.map((param) => (
                      <div key={param.label} className="flex items-center justify-between px-3 py-2">
                        <dt className="font-mono text-xs text-muted">{param.label}</dt>
                        <dd className="font-mono text-sm font-semibold text-ink">{param.value}</dd>
                      </div>
                    ))}
                  </dl>
                  <ul className="mt-3 space-y-1">
                    {profile.traits.map((trait) => (
                      <li key={trait} className="flex items-start gap-2 text-xs text-muted">
                        <span className="mt-1.5 size-1 shrink-0 rounded-full bg-slate-400" aria-hidden="true" />
                        {trait}
                      </li>
                    ))}
                  </ul>
                </article>
              )
            })}
          </div>

          <div className="mt-4 flex items-center gap-3 rounded-xl border border-dashed border-line px-4 py-3">
            <Truck className="size-4.5 shrink-0 text-muted" aria-hidden="true" />
            <p className="text-sm text-muted">
              Heavy vehicles are added in every run: <span className="font-mono font-semibold text-ink">trucks {truckFlow}</span>
            </p>
          </div>

          <div className="mt-6">
            <SubHeading className="text-[0.65rem]">Kaos Ratio · share of impatient drivers</SubHeading>
            <div className="mt-3 grid grid-cols-5 gap-1.5" role="list">
              {kaosRatios.map((ratio) => (
                <div key={ratio} role="listitem" className="flex flex-col items-center gap-1.5">
                  <div className="flex h-2 w-full overflow-hidden rounded-full bg-brand/15" aria-hidden="true">
                    <span className="h-full bg-ink" style={{ width: `${ratio * 100}%` }} />
                  </div>
                  <span className="font-mono text-xs font-semibold text-ink">{formatKaos(ratio)}</span>
                </div>
              ))}
            </div>
            <div className="mt-2 flex justify-between text-[0.7rem] text-subtle">
              <span>All compliant</span>
              <span>All impatient</span>
            </div>
          </div>
        </div>

        <div className="flex flex-col rounded-2xl border border-panel-line bg-panel p-6 text-white">
          <div className="flex items-end justify-between gap-4">
            <div>
              <p className="font-mono text-[0.68rem] font-semibold tracking-[0.14em] text-sky-300 uppercase">
                Evaluation matrix
              </p>
              <p className="mt-2 font-mono text-2xl font-bold sm:text-3xl">
                {evaluationMatrix.formula} = {evaluationMatrix.total}
              </p>
            </div>
            <p className="pb-1 text-right text-xs text-slate-400">SUMO runs</p>
          </div>

          <dl className="mt-6 grid flex-1 gap-3 sm:grid-cols-2">
            {evaluationMatrix.dimensions.map((dimension) => (
              <div key={dimension.id} className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
                <dt className="flex items-center justify-between text-sm font-semibold">
                  {dimension.label}
                  <span className="flex size-6 items-center justify-center rounded-md bg-white/10 font-mono text-xs">
                    {dimension.items.length}
                  </span>
                </dt>
                <dd className="mt-3 flex flex-wrap gap-1.5">
                  {dimension.items.map((item) => (
                    <Chip key={item.label} tone="dark">
                      {item.label}
                      {item.tag && <span className="ml-1.5 text-sky-300">· {item.tag}</span>}
                    </Chip>
                  ))}
                </dd>
              </div>
            ))}
          </dl>
        </div>
      </div>
    </ProjectSection>
  )
}
