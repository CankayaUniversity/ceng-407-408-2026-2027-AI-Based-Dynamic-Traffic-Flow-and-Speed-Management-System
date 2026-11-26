import { ArrowUpRight, Database, FileText, ShieldCheck } from 'lucide-react'
import { dataIntro, dataModes, docsIntro } from '../../data/projectContent'
import { documentationLinks, isConfiguredUrl } from '../../data/siteConfig'
import { ConfigurableLink, PendingBadge } from '../ConfigurableLink'
import { SectionHeader } from '../SectionHeader'
import { Chip, ProjectSection, SubHeading } from './ProjectSection'

export function DataSection() {
  return (
    <ProjectSection id="data">
      <SectionHeader {...dataIntro} />

      <div className="mt-10 grid gap-5 md:grid-cols-2">
        {dataModes.map((mode) => {
          const primary = mode.id === 'A'
          const Icon = primary ? Database : ShieldCheck
          return (
            <article
              key={mode.id}
              className={`flex flex-col rounded-2xl border p-6 ${
                primary ? 'border-brand/30 bg-surface shadow-sm shadow-brand/5' : 'border-dashed border-slate-300 bg-surface/60'
              }`}
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3">
                  <span
                    className={`flex size-10 items-center justify-center rounded-xl ${
                      primary ? 'bg-brand text-white' : 'bg-slate-100 text-muted'
                    }`}
                  >
                    <Icon className="size-5" aria-hidden="true" />
                  </span>
                  <h3 className="text-lg font-bold text-ink">{mode.name}</h3>
                </div>
                <Chip tone={primary ? 'brand' : 'light'}>{mode.status}</Chip>
              </div>
              <p className="mt-3 text-sm leading-relaxed text-muted">{mode.summary}</p>
              <div className="mt-5">
                <SubHeading className="text-[0.65rem]">Sources</SubHeading>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {mode.sources.map((source) => (
                    <Chip key={source}>{source}</Chip>
                  ))}
                </div>
              </div>
              <ul className="mt-5 space-y-2 border-t border-line pt-4">
                {mode.notes.map((note) => (
                  <li key={note} className="flex items-start gap-2 text-sm text-muted">
                    <span className="mt-2 size-1 shrink-0 rounded-full bg-slate-400" aria-hidden="true" />
                    {note}
                  </li>
                ))}
              </ul>
            </article>
          )
        })}
      </div>

      <div className="mt-14">
        <SectionHeader title={docsIntro.title} description={docsIntro.description} as="h3" />
        <ul className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {documentationLinks.map((doc) => {
            const ready = isConfiguredUrl(doc.href)
            return (
              <li key={doc.id}>
                <ConfigurableLink
                  href={doc.href}
                  pendingLabel={`${doc.label} will be published soon`}
                  className="group flex h-full flex-col rounded-2xl border border-line bg-surface p-5 transition"
                  linkClassName="hover:border-brand/40 hover:shadow-lg hover:shadow-slate-900/5"
                  pendingClassName="cursor-default"
                >
                  <div className="flex items-start justify-between gap-3">
                    <span className="flex size-9 items-center justify-center rounded-lg bg-brand-soft text-brand">
                      <FileText className="size-4.5" aria-hidden="true" />
                    </span>
                    {ready ? (
                      <ArrowUpRight
                        className="size-4.5 text-subtle transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-brand"
                        aria-hidden="true"
                      />
                    ) : (
                      <PendingBadge />
                    )}
                  </div>
                  <p className="mt-4 font-bold text-ink">{doc.label}</p>
                  {doc.standard && <p className="mt-0.5 font-mono text-xs font-medium text-brand">{doc.standard}</p>}
                  <p className="mt-2 flex-1 text-sm leading-relaxed text-muted">{doc.description}</p>
                  <p className="mt-4 font-mono text-[0.68rem] font-semibold tracking-wide text-subtle uppercase">{doc.phase}</p>
                </ConfigurableLink>
              </li>
            )
          })}
        </ul>
      </div>
    </ProjectSection>
  )
}
