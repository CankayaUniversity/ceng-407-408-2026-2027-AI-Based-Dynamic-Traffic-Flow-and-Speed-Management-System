import { finishedScenarios, plannedScenarios, totalRuns } from './categoryData'
import type { SectionCopy } from './types'

export interface ProjectSectionLink {
  id: string
  label: string
}

export const projectIntro: SectionCopy = {
  eyebrow: 'Project overview',
  title: 'From reactive limits to proactive, coordinated control',
  description:
    'Technical overview of the corridor, the AI pipeline, the safety architecture and the evaluation methodology defined in the Software Requirements Specification.',
}

export const projectSections: ProjectSectionLink[] = [
  { id: 'problem', label: 'Problem & Corridor' },
  { id: 'pipeline', label: 'AI Pipeline' },
  { id: 'safety', label: 'Modes & Safety' },
  { id: 'evaluation', label: 'Drivers & Evaluation' },
  { id: 'scenarios', label: 'Scenarios' },
  { id: 'results', label: 'Prototype Results' },
  { id: 'data', label: 'Data & Docs' },
]

export const problemSection: SectionCopy & { paragraphs: string[] } = {
  eyebrow: '01 · Problem statement',
  title: 'Why braking cascades into stop-and-go waves',
  paragraphs: [
    'On a signal-free urban arterial such as Eskişehir Yolu, peak-hour demand runs close to capacity. A single driver braking hard at a merge, a lane drop or an incident forces each follower to brake a little harder and a little later than the vehicle ahead.',
    'That disturbance does not stay put: it travels upstream against the flow as a shock wave, turning smooth traffic into repeated stop-and-go cycles that raise rear-end risk, fuel use and emissions long after the original cause has cleared.',
    'Conventional variable speed limits react only once speeds have already collapsed. This project lowers limits upstream before the wave arrives, using short-term forecasts, and coordinates neighbouring segments so that limits change gradually and safely.',
  ],
}

export interface SpecItem {
  label: string
  value: string
  detail?: string
}

export const corridorSpecs: SpecItem[] = [
  { label: 'Road, Categories 1–4', value: 'Ümitköy – Söğütözü', detail: 'Both directions · about 9 km · 3 lanes each' },
  { label: 'Road from Category 5 on', value: 'Ümitköy – Konya Yolu', detail: 'Both directions · 10.3 km · 4 lanes each · 7 interchanges' },
  { label: 'Network', value: 'SUMO 1.28', detail: 'Derived from OpenStreetMap' },
  { label: 'Segmentation', value: '14 segments', detail: 'Prototype and SRS · eastbound, 0.5–0.8 km each' },
  { label: 'Legal limit', value: '82 km/h', detail: 'Hard ceiling for every segment' },
  { label: 'Vehicle classes', value: '11', detail: 'With calm, normal and aggressive drivers · from Category 2 on' },
  { label: 'Discrete VSL set', value: '{50, 60, 70, 82}', detail: 'km/h' },
  { label: 'Timing', value: '5 s / 10 s / 30 s', detail: 'Sampling · logging · control step' },
]

export const incidentScenario: SectionCopy & { facts: SpecItem[] } = {
  eyebrow: 'Default incident scenario',
  title: 'Lane closure at km 6.9',
  description: 'The reference scenario reproduces a peak-hour bottleneck between ODTÜ and Söğütözü.',
  facts: [
    { label: 'Location', value: 'km 6.9', detail: 'ODTÜ – Söğütözü' },
    { label: 'Closure', value: '2 of 3', detail: 'Right lanes closed' },
    { label: 'Duration', value: 'Min 10–25', detail: 'Of a 60-minute peak-hour run' },
  ],
}

export const pipelineIntro: SectionCopy = {
  eyebrow: '02 · AI pipeline',
  title: 'Forecasting, detection and control',
  description: 'Three cooperating stages turn segment measurements into coordinated speed limits.',
}

export const forecastingContent = {
  title: 'Short-term forecasting',
  summary:
    'Graph neural networks learn spatial dependencies between neighbouring segments and temporal patterns in their history.',
  candidates: ['STGCN', 'DCRNN', 'Graph WaveNet'],
  targets: ['Segment speed', 'Flow', 'Congestion risk (0–1)'],
  horizons: ['5 min', '10 min', '15 min'],
  baselines: ['Persistence', 'Damped trend', 'LSTM / GRU'],
  metrics: ['MAE', 'RMSE', 'MAPE', 'F1 (congested class)'],
}

export const shockWaveContent = {
  title: 'Shock-wave detection',
  summary:
    'Triggers when the speed drop between adjacent segments exceeds 20 km/h, then estimates the upstream propagation speed of the wave.',
  trigger: 'Δv > 20 km/h',
  formula: { lhs: 'v', sub: 'sw', rhs: 'Δq / Δk' },
  formulaNote: 'Δq: change in flow · Δk: change in density across the wave front',
  classes: [
    { name: 'Moving jam', description: 'A wave that travels upstream after its cause has disappeared.' },
    { name: 'Bottleneck queue', description: 'A queue anchored at a fixed restriction such as a lane closure.' },
  ],
}

export const controllerContent: { title: string; summary: string; controllers: { name: string; tag: string; description: string }[] } = {
  title: 'VSL controllers',
  summary: 'A learned controller proposes limits; a proven rule-based controller stands behind it.',
  controllers: [
    {
      name: 'MARL controller',
      tag: 'Proposed',
      description:
        'Centralised training with decentralised execution (CTDE), e.g. MAPPO or DQN-based. Each segment is an agent choosing from the discrete limit set.',
    },
    {
      name: 'Rule-based fallback',
      tag: 'Prototype',
      description:
        'Deterministic threshold logic validated in the SUMO prototype. It takes over whenever the learned policy is unavailable.',
    },
  ],
}

export const safetyIntro: SectionCopy = {
  eyebrow: '03 · Operating modes & safety filter',
  title: 'Explicit precedence, hard invariants',
  description:
    'The system always runs in exactly one operating mode, and no limit reaches the road without passing the safety filter.',
}

export const evaluationIntro: SectionCopy = {
  eyebrow: '04 · Driver behaviour & evaluation',
  title: 'Kaos Ratio and the 300-run matrix',
  description:
    'The Kaos Ratio sets the share of impatient drivers in the simulated population, from 0.00 (fully compliant) to 1.00 (fully impatient).',
}

export const scenariosIntro: SectionCopy = {
  eyebrow: '05 · Simulation categories',
  title: `${finishedScenarios} of ${plannedScenarios} planned scenarios are finished`,
  description: `Categories 1–5 have ${totalRuns} recorded SUMO runs. They can be compared in the simulation dashboard, and selected runs can be replayed vehicle by vehicle.`,
}

export const resultsIntro: SectionCopy = {
  eyebrow: '06 · Prototype benchmark',
  title: 'Verified prototype results & CENG 408 targets',
  description:
    'The rule-based prototype reduces speed variance, stops and fuel use under the incident scenario. In later runs the same kind of rule raised the delay by 19–32% at ramps (4.2, 4.3 and 4.6) and by 67–148% under changing demand (Category 5). The MARL controller has to do better.',
}

export const dataIntro: SectionCopy = {
  eyebrow: '07 · Data strategy & documentation',
  title: 'Simulation-first, real data when available',
}

export interface DataMode {
  id: 'A' | 'B'
  name: string
  status: string
  summary: string
  sources: string[]
  notes: string[]
}

export const dataModes: DataMode[] = [
  {
    id: 'A',
    name: 'Mode A · Simulation-First',
    status: 'Primary',
    summary: 'All development and evaluation can be completed with simulated and public benchmark data.',
    sources: ['SUMO', 'METR-LA', 'PeMS-BAY'],
    notes: ['SUMO generates the Eskişehir Yolu training and evaluation data', 'Public graph-traffic benchmarks validate the forecasters'],
  },
  {
    id: 'B',
    name: 'Mode B · Real-Data Calibration',
    status: 'Conditional',
    summary: 'Used only if anonymised field data becomes available through KGM or an industrial partner.',
    sources: ['KGM', 'Industrial partner'],
    notes: ['Anonymised, segment-level aggregates only', 'Processed in compliance with KVKK'],
  },
]

export const docsIntro: SectionCopy = {
  title: 'Project documentation',
  description: 'Links are published here as each deliverable is released.',
}
