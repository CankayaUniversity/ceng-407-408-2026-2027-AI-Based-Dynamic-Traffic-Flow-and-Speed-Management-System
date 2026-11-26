import { TriangleAlert } from 'lucide-react'
import { corridorSpecs, incidentScenario, problemSection } from '../../data/projectContent'
import { corridor } from '../../data/corridorData'
import { SectionHeader } from '../SectionHeader'
import { ProjectSection, SubHeading } from './ProjectSection'

export function ProblemSection() {
  const { incident } = corridor
  const closureLeft = (incident.startMin / incident.runLengthMin) * 100
  const closureWidth = ((incident.endMin - incident.startMin) / incident.runLengthMin) * 100

  return (
    <ProjectSection id="problem" tone="white">
      <div className="grid gap-12 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)] lg:gap-16">
        <div>
          <SectionHeader eyebrow={problemSection.eyebrow} title={problemSection.title} />
          <div className="mt-6 space-y-4 text-base leading-relaxed text-muted">
            {problemSection.paragraphs.map((paragraph) => (
              <p key={paragraph.slice(0, 32)}>{paragraph}</p>
            ))}
          </div>
        </div>

        <div>
          <SubHeading>
            Corridor profile · {corridor.name}, {corridor.city}
          </SubHeading>
          <dl className="mt-4 grid gap-3 sm:grid-cols-2">
            {corridorSpecs.map((spec) => (
              <div key={spec.label} className="rounded-xl border border-line bg-canvas/60 p-4">
                <dt className="text-xs font-medium text-subtle">{spec.label}</dt>
                <dd className="mt-1.5 font-mono text-base font-semibold text-ink">{spec.value}</dd>
                {spec.detail && <dd className="mt-1 text-xs leading-relaxed text-muted">{spec.detail}</dd>}
              </div>
            ))}
          </dl>

          <div className="mt-6 overflow-hidden rounded-2xl border border-panel-line bg-panel text-white">
            <div className="flex items-start gap-3 px-5 pt-5">
              <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-white">
                <TriangleAlert className="size-4.5 text-flow-congested" aria-hidden="true" />
              </span>
              <div>
                <p className="font-mono text-[0.68rem] font-semibold tracking-[0.14em] text-sky-300 uppercase">
                  {incidentScenario.eyebrow}
                </p>
                <h3 className="mt-1 text-lg font-bold">{incidentScenario.title}</h3>
                <p className="mt-1 text-sm text-slate-400">{incidentScenario.description}</p>
              </div>
            </div>

            <dl className="mt-5 grid grid-cols-3 gap-px border-y border-panel-line bg-panel-line">
              {incidentScenario.facts.map((fact) => (
                <div key={fact.label} className="bg-panel px-4 py-3 sm:px-5">
                  <dt className="text-[0.7rem] text-slate-400">{fact.label}</dt>
                  <dd className="mt-1 font-mono text-sm font-semibold sm:text-base">{fact.value}</dd>
                  {fact.detail && <dd className="mt-0.5 text-[0.7rem] leading-snug text-slate-400">{fact.detail}</dd>}
                </div>
              ))}
            </dl>

            <div className="px-5 py-5">
              <p className="mb-2 text-xs text-slate-400">Peak-hour run timeline</p>
              <div className="relative h-7 rounded-md bg-slate-800" aria-hidden="true">
                <div
                  className="absolute inset-y-0 rounded-md bg-flow-congested"
                  style={{
                    left: `${closureLeft}%`,
                    width: `${closureWidth}%`,
                    backgroundImage:
                      'repeating-linear-gradient(135deg, rgb(255 255 255 / 0.22) 0 4px, transparent 4px 9px)',
                  }}
                />
                <span
                  className="absolute inset-y-0 flex items-center px-2 font-mono text-[0.68rem] font-semibold whitespace-nowrap text-white"
                  style={{ left: `${closureLeft}%` }}
                >
                  Lane closure
                </span>
              </div>
              <div className="relative mt-1.5 h-4 font-mono text-[0.65rem] text-slate-500" aria-hidden="true">
                {[0, incident.startMin, incident.endMin, incident.runLengthMin].map((minute) => (
                  <span
                    key={minute}
                    className="absolute -translate-x-1/2 whitespace-nowrap first:translate-x-0 last:-translate-x-full"
                    style={{ left: `${(minute / incident.runLengthMin) * 100}%` }}
                  >
                    {minute} min
                  </span>
                ))}
              </div>
              <p className="sr-only">
                Lane closure from minute {incident.startMin} to minute {incident.endMin} of a {incident.runLengthMin}
                -minute run.
              </p>
            </div>
          </div>
        </div>
      </div>
    </ProjectSection>
  )
}
