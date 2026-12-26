import type { LucideIcon } from 'lucide-react'
import { BrainCircuit, CarFront, Database, Network, Radar, ShieldCheck, Users, Waves, Workflow } from 'lucide-react'
import { finishedScenarios, plannedScenarios, totalRuns } from './categoryData'
import type { LinkAction, RichText, SectionCopy } from './types'

export const heroContent: {
  eyebrow: string
  title: string
  fullName: string
  subtitle: RichText
  facts: { label: string; value: string }[]
  primaryCta: LinkAction
  secondaryCta: LinkAction
} = {
  eyebrow: 'Çankaya University · CENG 407/408 Graduation Project',
  title: 'ARTIS',
  fullName: 'Adaptive Road Traffic Intelligence System',
  subtitle: [
    'AI-based dynamic traffic flow and speed management for Ankara’s ',
    { text: 'Eskişehir Yolu', strong: true },
    '. The planned system couples ',
    { text: 'Graph Neural Network (GNN)', strong: true },
    ' short-term forecasting (',
    { text: '5–15 min', mono: true },
    ') with ',
    { text: 'Multi-Agent Reinforcement Learning (MARL)', strong: true },
    ' and a deterministic safety filter to dampen stop-and-go shock waves.',
  ],
  facts: [
    { label: 'Recorded SUMO runs', value: String(totalRuns) },
    { label: 'Finished scenarios', value: `${finishedScenarios} of ${plannedScenarios}` },
    { label: 'Road per direction', value: '10.3 km' },
    { label: 'Speed limits (km/h)', value: '50 · 60 · 70 · 82' },
  ],
  primaryCta: { label: 'Explore Architecture', to: '/project' },
  secondaryCta: { label: 'Simulation Dashboard', to: '/simulation/', fullPageLoad: true },
}

export const categoriesSection: SectionCopy = {
  eyebrow: 'Simulation status',
  title: `Five categories simulated, ${totalRuns} runs`,
  description:
    'Each category studies one kind of problem on the road. The recorded runs can be explored in the simulation dashboard.',
}

export const metricsSection: SectionCopy = {
  eyebrow: 'Prototype results',
  title: 'Headline metrics from the SUMO prototype',
  description:
    'In the first incident prototype the rule-based controller smoothed the traffic with almost no change in travel time. In the later ramp and changing-demand scenarios the same kind of rule raised the delay, so coordinated, learned control is the next step.',
}

export interface PipelineStep {
  step: number
  title: string
  tag?: string
  description: string
  icon: LucideIcon
}

export const pipelineSection: SectionCopy = {
  eyebrow: 'System architecture',
  title: 'A closed-loop control pipeline',
  description:
    'Every control cycle moves from raw detector data to a validated speed limit on each of the 14 segments, with safety checks before anything reaches the road.',
}

export const pipelineSteps: PipelineStep[] = [
  {
    step: 1,
    title: 'Data Ingestion',
    tag: '5 s',
    description: 'Segment speed, flow and density sampled from SUMO via TraCI; anonymised KGM data only in conditional Mode B.',
    icon: Database,
  },
  {
    step: 2,
    title: '14-Segment Road Graph',
    tag: 'S01–S14',
    description: 'The corridor is modelled as a directed graph of segments with upstream and downstream adjacency.',
    icon: Network,
  },
  {
    step: 3,
    title: 'GNN Forecaster',
    tag: '5–15 min',
    description: 'Predicts segment speed, flow and congestion risk (0–1) at 5, 10 and 15 minute horizons.',
    icon: BrainCircuit,
  },
  {
    step: 4,
    title: 'Shock-Wave Detection',
    tag: '> 20 km/h',
    description: 'Flags adjacent-segment speed drops above 20 km/h and estimates how the wave travels upstream.',
    icon: Waves,
  },
  {
    step: 5,
    title: 'MARL + Rule-Based Fallback',
    tag: '30 s',
    description: 'Segment agents choose limits from {50, 60, 70, 82} km/h every 30 s, with the rule-based controller as fallback.',
    icon: Users,
  },
  {
    step: 6,
    title: 'Safety Filter & Dashboard',
    tag: 'NFR-8–14',
    description: 'Hard invariants validate every proposal before it is posted and surfaced to operators.',
    icon: ShieldCheck,
  },
]

export interface Pillar {
  title: string
  description: string
  highlight: string
  icon: LucideIcon
}

export const pillarsSection: SectionCopy = {
  eyebrow: 'Core pillars',
  title: 'What makes the approach different',
}

export const pillars: Pillar[] = [
  {
    title: 'Proactive Spatio-Temporal Forecasting',
    highlight: 'GNN over the road graph',
    icon: Radar,
    description:
      'Congestion is anticipated 5–15 minutes ahead, so limits change before a queue forms instead of reacting after speeds collapse, as conventional VSL does.',
  },
  {
    title: 'Coordinated Multi-Agent Control',
    highlight: 'CTDE MARL per segment',
    icon: Workflow,
    description:
      'Each segment is an agent trained with centralised training and decentralised execution, selecting discrete legal limits that work together along the corridor.',
  },
  {
    title: 'Safety-First Architecture',
    highlight: '4 operating modes',
    icon: ShieldCheck,
    description:
      'Override, Safe, Fallback and Normal modes plus a hard safety filter ensure that no illegal or abrupt limit is ever posted.',
  },
  {
    title: 'Realistic Turkish Driver Modeling',
    highlight: 'Kaos Ratio 0.00–1.00',
    icon: CarFront,
    description:
      'A custom Kaos Ratio shifts the simulated driver population from fully compliant to aggressive, impatient behaviour.',
  },
]

export const corridorSection: SectionCopy = {
  eyebrow: 'Corridor schematic',
  title: 'Eskişehir Yolu at a glance',
  description:
    'Select a segment to inspect it. Values are a static illustration of an incident snapshot, inspired by SRS Figure 5, not live simulation output.',
}
