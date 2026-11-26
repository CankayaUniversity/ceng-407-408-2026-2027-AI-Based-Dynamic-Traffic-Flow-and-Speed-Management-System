import { ArrowDown, ArrowUp, Target } from 'lucide-react'
import { benchmarkCaption, benchmarkRows, formatDelta, formatKaos, kaosRatios, marlTargets } from '../../data/metricsData'
import { resultsIntro } from '../../data/projectContent'
import { SectionHeader } from '../SectionHeader'
import { ProjectSection } from './ProjectSection'

function DeltaCell({ value }: { value: number }) {
  const favourable = value < 0
  const Icon = favourable ? ArrowDown : ArrowUp
  return (
    <span
      className={`relative inline-flex items-center justify-end gap-1 rounded-md px-2 py-1 font-mono text-sm font-semibold tabular-nums ${
        favourable ? 'bg-flow-free/[0.08] text-[#005a8c]' : 'bg-flow-congested/[0.08] text-[#a32a0e]'
      }`}
    >
      <Icon className="size-3.5 shrink-0" aria-hidden="true" />
      {formatDelta(value)}
      <span className="sr-only">{favourable ? '(improvement)' : '(deterioration)'}</span>
    </span>
  )
}

export function ResultsSection() {
  return (
    <ProjectSection id="results" tone="white">
      <SectionHeader {...resultsIntro} />

      <div className="mt-10 overflow-hidden rounded-2xl border border-line bg-surface">
        <p id="benchmark-caption" className="border-b border-line px-5 py-4 text-sm text-muted sm:px-6">
          {benchmarkCaption}
        </p>
        <div
          role="region"
          aria-labelledby="benchmark-caption"
          tabIndex={0}
          className="overflow-x-auto outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-inset"
        >
          <table aria-labelledby="benchmark-caption" className="w-full min-w-[720px] border-collapse text-left">
            <thead>
              <tr className="bg-canvas">
                <th
                  scope="col"
                  className="sticky left-0 z-10 border-b border-line bg-canvas px-5 py-3 text-xs font-semibold text-muted sm:px-6"
                >
                  Metric
                </th>
                {kaosRatios.map((ratio) => (
                  <th
                    key={ratio}
                    scope="col"
                    className="border-b border-line px-4 py-3 text-right font-mono text-xs font-semibold text-muted"
                  >
                    <span className="font-sans font-medium text-subtle">kaos </span>
                    {formatKaos(ratio)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {benchmarkRows.map((row) => (
                <tr key={row.id} className="group">
                  <th
                    scope="row"
                    className="sticky left-0 z-10 bg-white px-5 py-3 text-sm font-semibold whitespace-nowrap text-ink shadow-[1px_0_0_var(--color-line)] group-hover:bg-slate-50 sm:px-6"
                  >
                    {row.metric}
                    {row.detail && <span className="mt-0.5 block font-mono text-xs font-medium text-subtle">{row.detail}</span>}
                  </th>
                  {row.values.map((value, index) => (
                    <td key={`${row.id}-${kaosRatios[index]}`} className="px-4 py-3 text-right group-hover:bg-slate-50">
                      <DeltaCell value={value} />
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="flex flex-col gap-2 border-t border-line bg-canvas px-5 py-3 text-xs text-muted sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
            <span className="inline-flex items-center gap-1.5">
              <ArrowDown className="size-3.5 text-flow-free" aria-hidden="true" />
              Improvement vs. No Control
            </span>
            <span className="inline-flex items-center gap-1.5">
              <ArrowUp className="size-3.5 text-flow-congested" aria-hidden="true" />
              Deterioration vs. No Control
            </span>
          </div>
          <span className="sm:hidden">Scroll sideways to see all kaos ratios.</span>
        </div>
      </div>

      <aside className="mt-6 rounded-2xl border border-flow-unstable/40 bg-[#fdf6e7] p-6 sm:p-7" aria-labelledby="marl-targets">
        <div className="flex items-center gap-3">
          <span className="flex size-10 items-center justify-center rounded-xl bg-flow-unstable text-ink">
            <Target className="size-5" aria-hidden="true" />
          </span>
          <div>
            <p className="font-mono text-[0.68rem] font-semibold tracking-[0.14em] text-[#8a5a00] uppercase">
              CENG 408 objectives
            </p>
            <h3 id="marl-targets" className="text-lg font-bold text-ink">
              What MARL must improve in CENG 408
            </h3>
          </div>
        </div>
        <ol className="mt-5 grid gap-4 md:grid-cols-3">
          {marlTargets.map((target, index) => (
            <li key={target.title} className="rounded-xl border border-flow-unstable/30 bg-white/70 p-4">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-xs font-bold text-[#8a5a00]">{String(index + 1).padStart(2, '0')}</span>
                <span className="rounded border border-flow-unstable/40 px-1.5 py-px font-mono text-[0.68rem] font-semibold text-ink">
                  {target.ref}
                </span>
              </div>
              <p className="mt-2 text-sm font-bold text-ink">{target.title}</p>
              <p className="mt-1 text-sm leading-relaxed text-muted">{target.description}</p>
            </li>
          ))}
        </ol>
      </aside>
    </ProjectSection>
  )
}
