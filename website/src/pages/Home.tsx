import { ArrowRight, MonitorPlay } from 'lucide-react'
import { Link } from 'react-router-dom'
import { AppLink } from '../components/AppLink'
import { CategoryGrid } from '../components/CategoryGrid'
import { Container } from '../components/Container'
import { CorridorDiagram } from '../components/CorridorDiagram'
import { DocumentTitle } from '../components/layout/DocumentTitle'
import { Emblem } from '../components/layout/Logo'
import { RichTextView } from '../components/RichTextView'
import { SectionHeader } from '../components/SectionHeader'
import {
  categoriesSection,
  corridorSection,
  heroContent,
  metricsSection,
  pillars,
  pillarsSection,
  pipelineSection,
  pipelineSteps,
} from '../data/homeContent'
import { headlineFootnote, headlineMetrics } from '../data/metricsData'

export function Home() {
  return (
    <>
      <DocumentTitle />
      <Hero />
      <CategoriesSection />
      <MetricsStrip />
      <PipelineSection />
      <PillarsSection />
    </>
  )
}

function Hero() {
  return (
    <section className="relative isolate overflow-hidden bg-panel text-white">
      <div className="bg-grid-dark absolute inset-0 -z-10 [mask-image:radial-gradient(ellipse_at_top,black_30%,transparent_75%)]" />
      <div
        className="absolute -top-40 left-1/2 -z-10 h-[28rem] w-[56rem] -translate-x-1/2 rounded-full bg-brand/20 blur-3xl"
        aria-hidden="true"
      />

      <Container className="pt-14 pb-16 sm:pt-20 lg:pb-20">
        <div className="max-w-4xl">
          <p className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs font-semibold text-slate-200">
            <span className="size-1.5 rounded-full bg-sky-400" aria-hidden="true" />
            {heroContent.eyebrow}
          </p>
          <div className="mt-6 flex items-center gap-5 sm:gap-6">
            <Emblem className="size-20 shrink-0 rounded-2xl ring-1 ring-white/15 sm:size-28 sm:rounded-3xl" />
            <h1>
              <span className="block text-5xl leading-none font-extrabold tracking-tight sm:text-7xl">{heroContent.title}</span>
              <span className="mt-2 block text-lg leading-snug font-semibold text-balance text-sky-300 sm:mt-3 sm:text-2xl">
                {heroContent.fullName}
              </span>
            </h1>
          </div>
          <p className="mt-6 max-w-3xl text-base leading-relaxed text-pretty text-slate-300 sm:text-lg">
            <RichTextView
              content={heroContent.subtitle}
              strongClassName="font-semibold text-white"
              monoClassName="font-mono text-[0.9em] font-medium text-sky-200"
            />
          </p>

          <div className="mt-8 flex flex-col gap-3 sm:flex-row">
            <Link
              to={heroContent.primaryCta.to}
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-white px-5 py-3 text-sm font-semibold text-ink shadow-lg shadow-black/20 transition-colors hover:bg-slate-100"
            >
              {heroContent.primaryCta.label}
              <ArrowRight className="size-4" aria-hidden="true" />
            </Link>
            <AppLink
              to={heroContent.secondaryCta.to}
              fullPageLoad={heroContent.secondaryCta.fullPageLoad}
              className="inline-flex items-center justify-center gap-2 rounded-xl border border-white/15 bg-white/5 px-5 py-3 text-sm font-semibold text-white transition-colors hover:bg-white/10"
            >
              <MonitorPlay className="size-4" aria-hidden="true" />
              {heroContent.secondaryCta.label}
            </AppLink>
          </div>

          <dl className="mt-10 grid max-w-3xl grid-cols-2 gap-px overflow-hidden rounded-xl border border-white/10 bg-white/10 sm:grid-cols-4">
            {heroContent.facts.map((fact) => (
              <div key={fact.label} className="bg-panel px-4 py-3">
                <dt className="text-[0.7rem] font-medium text-slate-400">{fact.label}</dt>
                <dd className="mt-1 font-mono text-sm font-semibold text-white">{fact.value}</dd>
              </div>
            ))}
          </dl>
        </div>

        <div className="mt-14">
          <div className="mb-5 flex flex-col gap-1">
            <p className="font-mono text-xs font-semibold tracking-[0.14em] text-sky-300 uppercase">
              {corridorSection.eyebrow}
            </p>
            <h2 className="text-xl font-bold tracking-tight text-white">{corridorSection.title}</h2>
            <p className="max-w-3xl text-sm leading-relaxed text-slate-400">{corridorSection.description}</p>
          </div>
          <CorridorDiagram />
        </div>
      </Container>
    </section>
  )
}

function CategoriesSection() {
  return (
    <section className="py-16 sm:py-20" aria-labelledby="categories-heading">
      <Container>
        <SectionHeader {...categoriesSection} id="categories-heading" />
        <div className="mt-10">
          <CategoryGrid />
        </div>
      </Container>
    </section>
  )
}

function MetricsStrip() {
  return (
    <section className="border-y border-line bg-white py-16 sm:py-20" aria-labelledby="metrics-heading">
      <Container>
        <SectionHeader {...metricsSection} id="metrics-heading" />
        <ul className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {headlineMetrics.map((metric) => (
            <li
              key={metric.id}
              className="relative flex flex-col rounded-2xl border border-line bg-surface p-6 shadow-sm shadow-slate-900/[0.03]"
            >
              <span className="absolute inset-x-6 top-0 h-0.5 rounded-b-full bg-brand" aria-hidden="true" />
              <p className="text-sm font-semibold text-ink">{metric.label}</p>
              <p className="mt-3 font-mono text-[1.6rem] leading-tight font-bold tracking-tight text-ink tabular-nums">
                {metric.value.split(' to ').map((part, index) => (
                  <span key={part}>
                    {index > 0 && <span className="mx-1.5 font-sans text-base font-medium text-subtle">to</span>}
                    <span className="whitespace-nowrap">{part}</span>
                  </span>
                ))}
              </p>
              <p className="mt-3 text-sm text-muted">{metric.description}</p>
            </li>
          ))}
        </ul>
        <p className="mt-6 max-w-4xl text-xs leading-relaxed text-subtle italic">{headlineFootnote}</p>
      </Container>
    </section>
  )
}

function PipelineSection() {
  return (
    <section className="py-16 sm:py-24">
      <Container>
        <SectionHeader {...pipelineSection} />
        <ol className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {pipelineSteps.map((step, index) => {
            const Icon = step.icon
            const isLast = index === pipelineSteps.length - 1
            const arrowSm = !isLast && index % 2 === 0
            const arrowLg = !isLast && index % 3 !== 2
            return (
              <li
                key={step.step}
                className="group relative flex flex-col rounded-2xl border border-line bg-surface p-6 transition-shadow hover:shadow-lg hover:shadow-slate-900/5"
              >
                <div className="flex items-center justify-between">
                  <span className="flex size-11 items-center justify-center rounded-xl bg-brand-soft text-brand">
                    <Icon className="size-5" aria-hidden="true" />
                  </span>
                  <span className="font-mono text-xs font-semibold text-subtle">
                    STEP {String(step.step).padStart(2, '0')}
                  </span>
                </div>
                <h3 className="mt-5 flex flex-wrap items-center gap-2 text-base font-bold text-ink">
                  {step.title}
                  {step.tag && (
                    <span className="rounded-md border border-line bg-canvas px-1.5 py-0.5 font-mono text-[0.7rem] font-semibold text-muted">
                      {step.tag}
                    </span>
                  )}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-muted">{step.description}</p>
                {(arrowSm || arrowLg) && (
                  <span
                    className={`absolute top-1/2 -right-5 z-10 hidden size-6 -translate-y-1/2 items-center justify-center rounded-full border border-line bg-white text-subtle ${
                      arrowSm ? 'sm:flex' : ''
                    } ${arrowLg ? 'lg:flex' : 'lg:hidden'}`}
                    aria-hidden="true"
                  >
                    <ArrowRight className="size-3.5" />
                  </span>
                )}
              </li>
            )
          })}
        </ol>
        <p className="mt-6 flex items-center gap-2 font-mono text-xs text-subtle">
          <span className="inline-block h-px w-6 bg-slate-300" aria-hidden="true" />
          Loop repeats every 30 s control step; operator overrides can interrupt at any time.
        </p>
      </Container>
    </section>
  )
}

function PillarsSection() {
  return (
    <section className="border-t border-line bg-white py-16 sm:py-24">
      <Container>
        <SectionHeader
          {...pillarsSection}
          action={
            <Link
              to="/project"
              className="inline-flex items-center gap-2 text-sm font-semibold text-brand transition-colors hover:text-brand-strong"
            >
              Read the technical overview
              <ArrowRight className="size-4" aria-hidden="true" />
            </Link>
          }
        />
        <ul className="mt-12 grid gap-4 md:grid-cols-2">
          {pillars.map((pillar) => {
            const Icon = pillar.icon
            return (
              <li key={pillar.title} className="flex gap-5 rounded-2xl border border-line bg-canvas/60 p-6 sm:p-7">
                <span className="flex size-12 shrink-0 items-center justify-center rounded-xl bg-panel text-sky-300">
                  <Icon className="size-5" aria-hidden="true" />
                </span>
                <div>
                  <p className="font-mono text-[0.7rem] font-semibold tracking-wide text-brand uppercase">
                    {pillar.highlight}
                  </p>
                  <h3 className="mt-1.5 text-lg font-bold text-ink">{pillar.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-muted">{pillar.description}</p>
                </div>
              </li>
            )
          })}
        </ul>
      </Container>
    </section>
  )
}
