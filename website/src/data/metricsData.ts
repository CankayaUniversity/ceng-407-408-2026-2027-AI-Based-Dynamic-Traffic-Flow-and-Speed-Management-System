export interface HeadlineMetric {
  id: string
  value: string
  label: string
  description: string
}

/** Verified SUMO prototype results: rule-based VSL vs. No Control, incident scenario. */
export const headlineMetrics: HeadlineMetric[] = [
  {
    id: 'speed-std',
    value: '−20.4% to −24.3%',
    label: 'Speed Std. Deviation',
    description: 'Smoother corridor flow',
  },
  {
    id: 'stops',
    value: '−18.0% to −30.9%',
    label: 'Stops per Vehicle',
    description: 'Reduced stop-and-go cycles',
  },
  {
    id: 'fuel',
    value: '−5.0% to −5.7%',
    label: 'Fuel Consumption',
    description: 'Lower emissions, UN SDG 11 & 13',
  },
  {
    id: 'travel-time',
    value: '−0.9% to +2.2%',
    label: 'Travel Time Delta',
    description: 'Throughput preserved across kaos levels',
  },
]

export const headlineFootnote =
  'Rule-based SUMO prototype vs. No Control across 30 incident runs (5 kaos ratios × 3 seeds, ~2,050 eastbound vehicles/run).'

export const kaosRatios: readonly number[] = [0, 0.25, 0.5, 0.75, 1.0]

export interface BenchmarkRow {
  id: string
  metric: string
  detail?: string
  /** Percentage change vs. No Control, one value per kaos ratio (same order as `kaosRatios`). */
  values: number[]
}

export const benchmarkCaption =
  'Rule-Based VSL vs. No Control · Peak Incident scenario · percentage change per kaos ratio. For every metric listed, a negative change is favourable.'

export const benchmarkRows: BenchmarkRow[] = [
  { id: 'speed-std', metric: 'Speed Std. Dev.', values: [-23.3, -24.3, -23.2, -20.4, -22.4] },
  { id: 'stops', metric: 'Stops / Vehicle', values: [-21.3, -24.4, -24.6, -18.0, -30.9] },
  { id: 'travel-time', metric: 'Travel Time', values: [0.4, 2.2, 1.7, 0.7, -0.9] },
  { id: 'fuel', metric: 'Fuel / Vehicle', values: [-5.0, -5.7, -5.6, -5.7, -5.5] },
  { id: 'ttc', metric: 'Risky Approaches', detail: 'TTC < 1.5 s', values: [-6.0, 12.9, 13.1, 5.8, -15.4] },
  { id: 'drac', metric: 'Hard Braking', detail: 'DRAC > 3 m/s²', values: [-36.0, -0.3, -8.7, -4.6, -28.9] },
  { id: 'lane-changes', metric: 'Lane Changes / Vehicle', values: [45.4, 38.7, 28.3, 22.0, 16.9] },
]

export interface ImprovementTarget {
  title: string
  ref: string
  description: string
}

export const marlTargets: ImprovementTarget[] = [
  {
    title: 'Faster post-incident limit release',
    ref: 'NFR-14',
    description: 'Return segments to the legal limit sooner once the incident has cleared.',
  },
  {
    title: 'No 70/82 km/h boundary oscillation',
    ref: 'NFR-13',
    description: 'Eliminate repeated toggling between 70 and 82 km/h observed with the rule-based controller.',
  },
  {
    title: 'No rise in risky approaches',
    ref: 'TTC < 1.5 s',
    description: 'Prevent the +6–13% increase seen in mixed-compliance traffic (kaos 0.25–0.75).',
  },
]

export interface MatrixItem {
  label: string
  tag?: string
}

export interface MatrixDimension {
  id: string
  label: string
  items: MatrixItem[]
}

export const evaluationMatrix: { formula: string; total: number; dimensions: MatrixDimension[] } = {
  formula: '5 × 4 × 5 × 3',
  total: 300,
  dimensions: [
    {
      id: 'controllers',
      label: 'Controllers',
      items: [
        { label: 'No Control' },
        { label: 'MTFC' },
        { label: 'SPECIALIST-like' },
        { label: 'Rule-Based', tag: 'Prototype' },
        { label: 'MARL', tag: 'Proposed' },
      ],
    },
    {
      id: 'scenarios',
      label: 'Scenarios',
      items: [{ label: 'Low Demand' }, { label: 'Medium Demand' }, { label: 'High Demand' }, { label: 'Peak Incident' }],
    },
    {
      id: 'kaos',
      label: 'Kaos Ratios',
      items: [{ label: '0.00' }, { label: '0.25' }, { label: '0.50' }, { label: '0.75' }, { label: '1.00' }],
    },
    {
      id: 'seeds',
      label: 'Random Seeds',
      items: [{ label: '1' }, { label: '2' }, { label: '3' }],
    },
  ],
}

const MINUS = '\u2212'

export function formatDelta(value: number): string {
  const abs = Math.abs(value).toFixed(1)
  if (value > 0) return `+${abs}%`
  if (value < 0) return `${MINUS}${abs}%`
  return `${abs}%`
}

export function formatKaos(value: number): string {
  return value.toFixed(2)
}
