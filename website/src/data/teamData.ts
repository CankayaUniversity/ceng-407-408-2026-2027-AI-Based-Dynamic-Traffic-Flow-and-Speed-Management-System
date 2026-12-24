export interface ProfileLinks {
  /** Leave '' until available; empty links render as muted placeholders. */
  github: string
  linkedin: string
  email: string
}

export interface TeamMember {
  name: string
  role: string
  isLead?: boolean
  responsibility: string
  blurb: string
  links: ProfileLinks
}

export type TeamGroupId = 'simulation' | 'web' | 'requirements'

export interface TeamGroup {
  id: TeamGroupId
  title: string
  scope: string
  members: TeamMember[]
}

export interface Advisor {
  name: string
  title: string
  role: string
  department: string
  institution: string
  links: ProfileLinks
}

export const teamIntro = {
  eyebrow: 'The team',
  title: 'Six engineers, three responsibility pairs',
  description:
    'Final-year Computer Engineering students at Çankaya University, organised in pairs that own the simulation, the web platform and the requirements.',
}

export const advisorsIntro = {
  eyebrow: 'Academic advisors',
  title: 'Supervised by',
}

const emptyLinks = (): ProfileLinks => ({ github: '', linkedin: '', email: '' })

export const teamGroups: TeamGroup[] = [
  {
    id: 'simulation',
    title: 'Simulation & Control',
    scope: 'SUMO / TraCI · Network, Scenarios, Controllers',
    members: [
      {
        name: 'Enes Kaan Çağlar',
        role: 'Team Leader',
        isLead: true,
        responsibility: 'Simulation (SUMO/TraCI): network, scenarios, controllers',
        blurb:
          'Leads the team and coordinates the SUMO/TraCI simulation work: the Eskişehir Yolu network, incident scenarios and VSL controllers.',
        links: emptyLinks(),
      },
      {
        name: 'Gökhan Güler',
        role: 'Simulation & Control',
        responsibility: 'Simulation (SUMO/TraCI): network, scenarios, controllers',
        blurb:
          'Builds the SUMO/TraCI simulation stack: corridor network, demand and incident scenarios, and controller integration.',
        links: emptyLinks(),
      },
    ],
  },
  {
    id: 'web',
    title: 'Web Platform & Visualization',
    scope: 'Project Website & Web Dashboard',
    members: [
      {
        name: 'Ege Yüce',
        role: 'Web Platform',
        responsibility: 'Project website and web dashboard',
        blurb: 'Develops the project website and the web dashboard used to monitor, replay and compare controller runs.',
        links: emptyLinks(),
      },
      {
        name: 'Bora Kavuncu',
        role: 'Web Platform',
        responsibility: 'Project website and web dashboard',
        blurb: 'Develops the project website and the web dashboard used to monitor, replay and compare controller runs.',
        links: emptyLinks(),
      },
    ],
  },
  {
    id: 'requirements',
    title: 'Systems & Requirements Engineering',
    scope: 'SRS & Verification',
    members: [
      {
        name: 'Şükrü Yavuz Yardımcı',
        role: 'Requirements & Verification',
        responsibility: 'Requirements (SRS), testing and verification',
        blurb:
          'Authors the Software Requirements Specification and the safety filter test suite that checks the controller limits against it.',
        links: { ...emptyLinks(), github: 'https://github.com/yavuzyrdmci' },
      },
      {
        name: 'Ömer Alpşahin',
        role: 'Requirements',
        responsibility: 'Requirements documentation (SRS)',
        blurb: 'Authors the Software Requirements Specification, keeping functional and non-functional requirements traceable.',
        links: emptyLinks(),
      },
    ],
  },
]

export const advisors: Advisor[] = [
  {
    name: 'Abdülkadir Görür',
    title: 'Asst. Prof. Dr.',
    role: 'Academic Advisor',
    department: 'Department of Computer Engineering',
    institution: 'Çankaya University',
    links: emptyLinks(),
  },
  {
    name: 'Serdar Arslan',
    title: 'Asst. Prof. Dr.',
    role: 'Academic Advisor',
    department: 'Department of Computer Engineering',
    institution: 'Çankaya University',
    links: emptyLinks(),
  },
]

export function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/)
  const first = parts[0]?.charAt(0) ?? ''
  const last = parts.length > 1 ? (parts[parts.length - 1]?.charAt(0) ?? '') : ''
  return `${first}${last}`.toLocaleUpperCase('tr-TR')
}
