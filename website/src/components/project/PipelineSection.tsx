import { BrainCircuit, Cpu, Waves } from 'lucide-react'
import { controllerContent, forecastingContent, pipelineIntro, shockWaveContent } from '../../data/projectContent'
import { SectionHeader } from '../SectionHeader'
import { Chip, ProjectSection, SubHeading } from './ProjectSection'

function ChipGroup({ label, items, tone = 'light' }: { label: string; items: string[]; tone?: 'light' | 'brand' }) {
  return (
    <div>
      <SubHeading className="text-[0.65rem]">{label}</SubHeading>
      <div className="mt-2 flex flex-wrap gap-1.5">
        {items.map((item) => (
          <Chip key={item} tone={tone}>
            {item}
          </Chip>
        ))}
      </div>
    </div>
  )
}

export function PipelineSection() {
  const { formula } = shockWaveContent

  return (
    <ProjectSection id="pipeline">
      <SectionHeader {...pipelineIntro} />

      <div className="mt-10 grid gap-5 lg:grid-cols-3">
        <article className="flex flex-col rounded-2xl border border-line bg-surface p-6 lg:col-span-2">
          <div className="flex items-center gap-3">
            <span className="flex size-10 items-center justify-center rounded-xl bg-brand-soft text-brand">
              <BrainCircuit className="size-5" aria-hidden="true" />
            </span>
            <h3 className="text-lg font-bold text-ink">{forecastingContent.title}</h3>
          </div>
          <p className="mt-3 text-sm leading-relaxed text-muted">{forecastingContent.summary}</p>
          <div className="mt-6 grid gap-5 sm:grid-cols-2">
            <ChipGroup label="GNN candidates" items={forecastingContent.candidates} tone="brand" />
            <ChipGroup label="Predicted per segment" items={forecastingContent.targets} />
            <ChipGroup label="Horizons" items={forecastingContent.horizons} />
            <ChipGroup label="Baselines" items={forecastingContent.baselines} />
          </div>
          <div className="mt-auto pt-6">
            <div className="border-t border-line pt-5">
              <ChipGroup label="Evaluation metrics" items={forecastingContent.metrics} />
            </div>
          </div>
        </article>

        <article className="flex flex-col rounded-2xl border border-panel-line bg-panel p-6 text-white">
          <div className="flex items-center gap-3">
            <span className="flex size-10 items-center justify-center rounded-xl bg-white/10 text-sky-300">
              <Waves className="size-5" aria-hidden="true" />
            </span>
            <h3 className="text-lg font-bold">{shockWaveContent.title}</h3>
          </div>
          <p className="mt-3 text-sm leading-relaxed text-slate-300">{shockWaveContent.summary}</p>

          <div className="mt-5 grid grid-cols-2 gap-3">
            <div className="rounded-xl border border-white/10 bg-white/5 p-3">
              <p className="text-[0.68rem] text-slate-400">Trigger</p>
              <p className="mt-1 font-mono text-sm font-semibold">{shockWaveContent.trigger}</p>
            </div>
            <div className="rounded-xl border border-white/10 bg-white/5 p-3">
              <p className="text-[0.68rem] text-slate-400">Wave speed</p>
              <p className="mt-1 font-mono text-sm font-semibold" aria-label="v s w equals delta q over delta k">
                {formula.lhs}
                <sub className="text-[0.7em]">{formula.sub}</sub> = {formula.rhs}
              </p>
            </div>
          </div>
          <p className="mt-2 font-mono text-[0.68rem] leading-relaxed text-slate-500">{shockWaveContent.formulaNote}</p>

          <ul className="mt-5 space-y-3 border-t border-white/10 pt-5">
            {shockWaveContent.classes.map((item) => (
              <li key={item.name}>
                <p className="text-sm font-semibold">{item.name}</p>
                <p className="mt-0.5 text-xs leading-relaxed text-slate-400">{item.description}</p>
              </li>
            ))}
          </ul>
        </article>
      </div>

      <article className="mt-5 rounded-2xl border border-line bg-surface p-6">
        <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between md:gap-8">
          <div className="flex shrink-0 items-center gap-3">
            <span className="flex size-10 items-center justify-center rounded-xl bg-brand-soft text-brand">
              <Cpu className="size-5" aria-hidden="true" />
            </span>
            <h3 className="text-lg font-bold whitespace-nowrap text-ink">{controllerContent.title}</h3>
          </div>
          <p className="text-sm text-muted md:max-w-md md:text-right">{controllerContent.summary}</p>
        </div>
        <div className="mt-5 grid gap-4 md:grid-cols-2">
          {controllerContent.controllers.map((controller, index) => (
            <div
              key={controller.name}
              className={`rounded-xl border p-5 ${index === 0 ? 'border-brand/25 bg-brand-soft/60' : 'border-line bg-canvas/60'}`}
            >
              <div className="flex items-center justify-between gap-3">
                <p className="font-bold text-ink">{controller.name}</p>
                <Chip tone={index === 0 ? 'brand' : 'light'}>{controller.tag}</Chip>
              </div>
              <p className="mt-2 text-sm leading-relaxed text-muted">{controller.description}</p>
            </div>
          ))}
        </div>
      </article>
    </ProjectSection>
  )
}
