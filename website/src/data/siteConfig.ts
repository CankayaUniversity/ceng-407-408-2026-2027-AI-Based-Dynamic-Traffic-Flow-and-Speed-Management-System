export interface NavItem {
  label: string
  to: string
  /** Served by another app on the same origin: render a plain <a> (full page load), never a client-side route. */
  fullPageLoad?: boolean
}

/** Streamlit simulation dashboard, served on this origin by the dev proxy / reverse proxy (see README). */
export const simulationDashboardPath = '/simulation/'

export interface SiteConfig {
  /** Official project title used in the course documents. */
  title: string
  shortTitle: string
  fullName: string
  tagline: string
  institution: string
  department: string
  courses: string
  year: number
  /** External URLs — leave as '' until published; the UI then renders a "pending" state instead of a dead link. */
  githubUrl: string
  githubWikiUrl: string
  srsDocumentUrl: string
  sddTestPlanUrl: string
  userManualUrl: string
  externalDashboardUrl: string
  demoVideoUrl: string
}

export const siteConfig: SiteConfig = {
  title: 'AI-Based Dynamic Traffic Flow and Speed Management System',
  shortTitle: 'ARTIS',
  fullName: 'Adaptive Road Traffic Intelligence System',
  tagline: 'Dynamic VSL · Eskişehir Yolu',
  institution: 'Çankaya University',
  department: 'Department of Computer Engineering',
  courses: 'CENG 407 / CENG 408',
  year: 2026,
  githubUrl: 'https://github.com/CankayaUniversity/ceng-407-408-2026-2027-AI-Based-Dynamic-Traffic-Flow-and-Speed-Management-System',
  githubWikiUrl: 'https://github.com/CankayaUniversity/ceng-407-408-2026-2027-AI-Based-Dynamic-Traffic-Flow-and-Speed-Management-System/wiki',
  srsDocumentUrl: 'https://github.com/CankayaUniversity/ceng-407-408-2026-2027-AI-Based-Dynamic-Traffic-Flow-and-Speed-Management-System/blob/main/SRS.pdf',
  sddTestPlanUrl: '',
  userManualUrl: '',
  externalDashboardUrl: '',
  demoVideoUrl: '',
}

export const navItems: NavItem[] = [
  { label: 'Home', to: '/' },
  { label: 'Project', to: '/project' },
  { label: 'Team', to: '/team' },
  { label: 'Simulation', to: simulationDashboardPath, fullPageLoad: true },
]

export interface DocumentationLink {
  id: string
  label: string
  standard?: string
  description: string
  href: string
  phase: string
}

/** A file on the main branch of the project repository. */
const repoFile = (path: string) => `${siteConfig.githubUrl}/blob/main/${path}`

export const documentationLinks: DocumentationLink[] = [
  {
    id: 'srs',
    label: 'SRS Document',
    standard: 'IEEE 830 / ISO 29148',
    description: 'Software Requirements Specification covering functional, non-functional, interface and data requirements.',
    href: siteConfig.srsDocumentUrl,
    phase: 'CENG 407',
  },
  {
    id: 'literature',
    label: 'Literature Review',
    description: 'Survey of variable speed limit control, short-term traffic forecasting and reinforcement learning work behind the project.',
    href: repoFile('Literature_Review.pdf'),
    phase: 'CENG 407',
  },
  {
    id: 'dataset',
    label: 'Dataset Description & Preprocessing',
    description: 'Simulation datasets, their schema and quality checks, and the train / validation / test split.',
    href: repoFile('Dataset_Description_and_Preprocessing.pdf'),
    phase: 'CENG 407',
  },
  {
    id: 'workplan',
    label: 'Project Work Plan',
    description: 'Work packages, responsibilities, milestones and risks for CENG 407 and CENG 408.',
    href: repoFile('Project_Work_Plan.pdf'),
    phase: 'CENG 407',
  },
  {
    id: 'methodology',
    label: 'Methodology',
    description: 'GNN forecasting model, MARL reward design, safety filter algorithm and evaluation plan.',
    href: repoFile('Methodology.pdf'),
    phase: 'CENG 407',
  },
  {
    id: 'final-report',
    label: 'CENG 407 Final Report',
    description: 'Combined report of the first term: problem definition, requirements, data, methodology and baseline results.',
    href: repoFile('Final_Project_Report.pdf'),
    phase: 'CENG 407',
  },
  {
    id: 'presentation',
    label: 'CENG 407 Presentation',
    description: 'Slides of the first term: problem, requirements, design, findings by category and the demo.',
    href: `${siteConfig.githubWikiUrl}/Project-Presentation`,
    phase: 'CENG 407',
  },
  {
    id: 'appendix-a',
    label: 'Report Appendix A',
    description: 'Mandatory project report supplement form for CENG 407.',
    href: repoFile('Project_Report_Appendix_A.pdf'),
    phase: 'CENG 407',
  },
  {
    id: 'repo',
    label: 'GitHub Repository',
    description: 'Source code for the SUMO/TraCI simulation, VSL controllers and the web platform.',
    href: siteConfig.githubUrl,
    phase: 'CENG 407 · 408',
  },
  {
    id: 'wiki',
    label: 'GitHub Wiki',
    description: 'Project documentation, design notes and environment setup guides.',
    href: siteConfig.githubWikiUrl,
    phase: 'CENG 407 · 408',
  },
  {
    id: 'sdd',
    label: 'SDD & Test Plan',
    description: 'Software Design Description and the verification test plan for the full system.',
    href: siteConfig.sddTestPlanUrl,
    phase: 'CENG 408',
  },
  {
    id: 'manual',
    label: 'User Manual & API Docs',
    description: 'Operator manual for the dashboard plus REST and WebSocket interface reference.',
    href: siteConfig.userManualUrl,
    phase: 'CENG 408',
  },
]

export function isConfiguredUrl(url: string | undefined): url is string {
  return typeof url === 'string' && url.trim().length > 0
}
