import type { LucideIcon } from 'lucide-react'
import { ChartColumnBig, History, MonitorPlay } from 'lucide-react'
import type { RichText, SectionCopy } from './types'

export const simulationStatus = {
  label: 'Interactive Dashboard',
  state: 'Integration Pending (CENG 408)',
}

export const simulationIntro: SectionCopy & { body: RichText } = {
  eyebrow: 'Simulation portal',
  title: 'The interactive dashboard is on its way',
  body: [
    'The standalone interactive dashboard connects to the Python/SUMO backend through the ',
    { text: 'SI-4', mono: true },
    ' WebSocket stream and the ',
    { text: 'CI-1', mono: true },
    ' REST API. It will be linked or embedded on this page in the next phase of the project.',
  ],
}

export interface DashboardView {
  id: string
  name: string
  refs: string
  icon: LucideIcon
  summary: string
  features: string[]
}

export const viewsSection: SectionCopy = {
  eyebrow: 'Planned views',
  title: 'Three dashboard views from the SRS',
}

export const dashboardViews: DashboardView[] = [
  {
    id: 'live',
    name: 'Live View',
    refs: 'UI-1 – UI-4',
    icon: MonitorPlay,
    summary: 'Real-time monitoring of all 14 corridor segments, updated every 30 s.',
    features: [
      'Per-segment 5 / 10 / 15 min GNN forecasts',
      'Alert panel for shock waves and incidents',
      'Operator Accept / Reject / Override controls',
    ],
  },
  {
    id: 'replay',
    name: 'Replay View',
    refs: 'UI-5',
    icon: History,
    summary: 'Time-slider playback of completed DI-1 SUMO runs.',
    features: ['Time–space heatmaps of speed and speed limit', 'Per-segment time series', 'Step through any completed run'],
  },
  {
    id: 'compare',
    name: 'Compare View',
    refs: 'UI-6',
    icon: ChartColumnBig,
    summary: 'Benchmark controllers side by side across the evaluation matrix.',
    features: [
      'Demand scenarios and kaos ratios',
      'Driver types: Compliant / Impatient / Truck',
      'Export to CSV / PNG / PDF',
    ],
  },
]

export const portalActions = {
  title: 'Access the dashboard',
  description: 'These actions activate automatically once their links are configured.',
  dashboard: {
    label: 'Open Interactive Dashboard',
    pendingNote: 'The external dashboard URL has not been published yet.',
    ref: 'External portal',
  },
  demo: {
    label: 'Watch Recorded Demo',
    pendingNote: 'A recorded demo video will be added here.',
    ref: 'FR-7.13',
  },
}
