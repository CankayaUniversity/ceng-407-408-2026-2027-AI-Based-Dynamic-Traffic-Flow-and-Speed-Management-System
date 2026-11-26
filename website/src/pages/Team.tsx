import { Crown, GraduationCap, LayoutDashboard, Route, ScrollText } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { Container } from '../components/Container'
import { DocumentTitle } from '../components/layout/DocumentTitle'
import { ProfileLinks } from '../components/ProfileLinks'
import { SectionHeader } from '../components/SectionHeader'
import {
  advisors,
  advisorsIntro,
  getInitials,
  teamGroups,
  teamIntro,
  type Advisor,
  type TeamGroupId,
  type TeamMember,
} from '../data/teamData'

const groupIcon: Record<TeamGroupId, LucideIcon> = {
  simulation: Route,
  web: LayoutDashboard,
  requirements: ScrollText,
}

export function Team() {
  return (
    <>
      <DocumentTitle title="Team" />
      <header className="bg-grid-light border-b border-line bg-white">
        <Container className="py-14 sm:py-16">
          <SectionHeader {...teamIntro} as="h1" />
        </Container>
      </header>

      <section className="py-14 sm:py-20" aria-label="Student engineering team">
        <Container className="space-y-12">
          {teamGroups.map((group, index) => {
            const Icon = groupIcon[group.id]
            return (
              <div key={group.id} className="grid gap-6 lg:grid-cols-[16rem_minmax(0,1fr)] lg:gap-10">
                <div className="lg:pt-2">
                  <div className="flex items-center gap-3 lg:flex-col lg:items-start">
                    <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-panel text-sky-300">
                      <Icon className="size-5" aria-hidden="true" />
                    </span>
                    <div>
                      <p className="font-mono text-[0.68rem] font-semibold tracking-[0.14em] text-subtle uppercase">
                        Pair {String(index + 1).padStart(2, '0')}
                      </p>
                      <h2 className="text-lg font-bold text-ink">{group.title}</h2>
                    </div>
                  </div>
                  <p className="mt-2 font-mono text-xs leading-relaxed text-muted">{group.scope}</p>
                </div>
                <ul className="grid gap-4 sm:grid-cols-2">
                  {group.members.map((member) => (
                    <li key={member.name}>
                      <MemberCard member={member} />
                    </li>
                  ))}
                </ul>
              </div>
            )
          })}
        </Container>
      </section>

      <section className="border-t border-line bg-white py-14 sm:py-20" aria-labelledby="advisors-heading">
        <Container>
          <SectionHeader {...advisorsIntro} id="advisors-heading" />
          <ul className="mt-8 grid gap-5 md:grid-cols-2">
            {advisors.map((advisor) => (
              <li key={advisor.name}>
                <AdvisorCard advisor={advisor} />
              </li>
            ))}
          </ul>
        </Container>
      </section>
    </>
  )
}

function MemberCard({ member }: { member: TeamMember }) {
  return (
    <article
      className={`flex h-full flex-col rounded-2xl border bg-surface p-6 transition-shadow hover:shadow-lg hover:shadow-slate-900/5 ${
        member.isLead ? 'border-brand/35 ring-1 ring-brand/10' : 'border-line'
      }`}
    >
      <div className="flex items-start justify-between gap-4">
        <span
          className={`flex size-14 shrink-0 items-center justify-center rounded-2xl font-mono text-lg font-bold ${
            member.isLead ? 'bg-brand text-white' : 'bg-panel text-white'
          }`}
          aria-hidden="true"
        >
          {getInitials(member.name)}
        </span>
        <span
          className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-semibold ${
            member.isLead ? 'border-brand/25 bg-brand-soft text-brand-strong' : 'border-line bg-canvas text-muted'
          }`}
        >
          {member.isLead && <Crown className="size-3.5" aria-hidden="true" />}
          {member.role}
        </span>
      </div>
      <h3 className="mt-5 text-lg font-bold text-ink">{member.name}</h3>
      <p className="mt-1 font-mono text-xs leading-relaxed text-brand">{member.responsibility}</p>
      <p className="mt-3 flex-1 text-sm leading-relaxed text-muted">{member.blurb}</p>
      <div className="mt-5 border-t border-line pt-4">
        <ProfileLinks name={member.name} links={member.links} />
      </div>
    </article>
  )
}

function AdvisorCard({ advisor }: { advisor: Advisor }) {
  return (
    <article className="relative flex h-full flex-col overflow-hidden rounded-2xl border border-panel-line bg-panel p-6 text-white sm:p-7">
      <div className="bg-grid-dark absolute inset-0 opacity-60" aria-hidden="true" />
      <div className="relative flex items-start gap-5">
        <span
          className="flex size-16 shrink-0 items-center justify-center rounded-2xl border border-white/15 bg-white/5 font-mono text-xl font-bold"
          aria-hidden="true"
        >
          {getInitials(advisor.name)}
        </span>
        <div className="min-w-0">
          <p className="inline-flex items-center gap-1.5 rounded-full border border-sky-300/30 bg-sky-300/10 px-2.5 py-0.5 text-xs font-semibold text-sky-200">
            <GraduationCap className="size-3.5" aria-hidden="true" />
            {advisor.role}
          </p>
          <h3 className="mt-3 text-xl font-bold">
            <span className="font-medium text-slate-300">{advisor.title} </span>
            {advisor.name}
          </h3>
          <p className="mt-1 text-sm text-slate-400">{advisor.department}</p>
          <p className="text-sm text-slate-400">{advisor.institution}</p>
        </div>
      </div>
    </article>
  )
}
