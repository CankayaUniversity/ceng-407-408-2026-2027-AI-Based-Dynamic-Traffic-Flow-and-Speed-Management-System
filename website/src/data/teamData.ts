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
  title: 'The six people behind ARTIS',
  description:
    'Final-year Computer Engineering students at Çankaya University, working in three pairs: simulation and data, website and dashboard, requirements and verification.',
}

export const advisorsIntro = {
  eyebrow: 'Academic advisors',
  title: 'Supervised by',
}

const emptyLinks = (): ProfileLinks => ({ github: '', linkedin: '', email: '' })

export const teamGroups: TeamGroup[] = [
  {
    id: 'simulation',
    title: 'Simulation and Data',
    scope: 'SUMO / TraCI · scenarios, datasets, speed control',
    members: [
      {
        name: 'Enes Kaan Çağlar',
        role: 'Team Leader',
        isLead: true,
        responsibility: 'Simulation and data (SUMO/TraCI)',
        blurb:
          'Leads the team and works on the SUMO model of Eskişehir Yolu, the recorded runs, the datasets and the vehicle replay in the dashboard.',
        links: emptyLinks(),
      },
      {
        name: 'Gökhan Güler',
        role: 'Simulation and Data',
        responsibility: 'Simulation and data (SUMO/TraCI)',
        blurb:
          'Works on the SUMO road model, the scenarios of each category, the rule-based speed control experiments and the learning tables.',
        links: emptyLinks(),
      },
    ],
  },
  {
    id: 'web',
    title: 'Website and Dashboard',
    scope: 'Project website · Streamlit dashboard',
    members: [
      {
        name: 'Ege Yüce',
        role: 'Website and Dashboard',
        responsibility: 'Project website and web dashboard',
        blurb: 'Develops the project website and the dashboard used to replay and compare the recorded simulation runs, with their data checks and setup.',
        links: emptyLinks(),
      },
      {
        name: 'Bora Kavuncu',
        role: 'Website and Dashboard',
        responsibility: 'Project website and web dashboard',
        blurb: 'Develops the project website and the dashboard used to replay and compare the recorded simulation runs, with their data checks and setup.',
        links: emptyLinks(),
      },
    ],
  },
  {
    id: 'requirements',
    title: 'Requirements and Verification',
    scope: 'SRS · safety filter tests',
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
