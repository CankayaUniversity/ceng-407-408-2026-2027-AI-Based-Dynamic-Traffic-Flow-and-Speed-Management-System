export type FlowStatus = 'free' | 'unstable' | 'congested'

export type SpeedLimit = 50 | 60 | 70 | 82

export const SPEED_LIMITS: readonly SpeedLimit[] = [50, 60, 70, 82]
export const LEGAL_LIMIT_KMH = 82

/** NFR-22 thresholds: Free Flow ≥ 57 km/h, Congested < 33 km/h, Unstable in between. */
export const FREE_FLOW_MIN_KMH = 57
export const CONGESTED_BELOW_KMH = 33

/** Shock-wave detection trigger: adjacent-segment speed drop above this value. */
export const SHOCK_WAVE_DROP_KMH = 20

export interface FlowStatusMeta {
  label: string
  range: string
  color: string
  /** Secondary, non-colour cue so status never relies on hue alone. */
  pattern: string
}

export const flowStatusMeta: Record<FlowStatus, FlowStatusMeta> = {
  free: {
    label: 'Free Flow',
    range: '≥ 57 km/h',
    color: '#0072B2',
    pattern: 'none',
  },
  unstable: {
    label: 'Unstable',
    range: '33–57 km/h',
    color: '#E69F00',
    pattern: 'repeating-linear-gradient(135deg, rgb(255 255 255 / 0.32) 0 3px, transparent 3px 7px)',
  },
  congested: {
    label: 'Congested',
    range: '< 33 km/h',
    color: '#CC3311',
    pattern:
      'repeating-linear-gradient(45deg, rgb(255 255 255 / 0.28) 0 2px, transparent 2px 6px), repeating-linear-gradient(135deg, rgb(255 255 255 / 0.28) 0 2px, transparent 2px 6px)',
  },
}

export const flowStatusOrder: FlowStatus[] = ['free', 'unstable', 'congested']

export function getFlowStatus(speedKmh: number): FlowStatus {
  if (speedKmh >= FREE_FLOW_MIN_KMH) return 'free'
  if (speedKmh < CONGESTED_BELOW_KMH) return 'congested'
  return 'unstable'
}

export const corridor = {
  name: 'Eskişehir Yolu',
  city: 'Ankara',
  direction: 'Eastbound',
  origin: 'Ümitköy',
  destination: 'Söğütözü',
  lengthKm: 8.84,
  segmentCount: 14,
  incident: {
    km: 6.9,
    location: 'ODTÜ – Söğütözü',
    lanes: '2 of 3 right lanes closed',
    window: 'Minutes 10–25',
    runLengthMin: 60,
    startMin: 10,
    endMin: 25,
  },
} as const

export interface CorridorSegment {
  id: string
  startKm: number
  endKm: number
  /** Illustrative snapshot values for the static schematic — not simulation output. */
  speedKmh: number
  limitKmh: SpeedLimit
  risk15: number
  note?: string
}

export const segments: CorridorSegment[] = [
  { id: 'S01', startKm: 0.0, endKm: 0.6, speedKmh: 74, limitKmh: 82, risk15: 0.05, note: 'Corridor entry from Ümitköy. Legal limit in force.' },
  { id: 'S02', startKm: 0.6, endKm: 1.25, speedKmh: 76, limitKmh: 82, risk15: 0.06 },
  { id: 'S03', startKm: 1.25, endKm: 1.95, speedKmh: 73, limitKmh: 82, risk15: 0.08 },
  { id: 'S04', startKm: 1.95, endKm: 2.5, speedKmh: 71, limitKmh: 82, risk15: 0.1 },
  { id: 'S05', startKm: 2.5, endKm: 3.1, speedKmh: 69, limitKmh: 82, risk15: 0.14 },
  { id: 'S06', startKm: 3.1, endKm: 3.85, speedKmh: 66, limitKmh: 82, risk15: 0.22 },
  { id: 'S07', startKm: 3.85, endKm: 4.47, speedKmh: 61, limitKmh: 82, risk15: 0.35, note: 'Rising forecast risk upstream of the queue; limit still at 82 km/h.' },
  { id: 'S08', startKm: 4.47, endKm: 5.05, speedKmh: 55, limitKmh: 70, risk15: 0.58, note: 'Gentle first warning: 82 → 70 km/h, within the 20 km/h single-step bound.' },
  { id: 'S09', startKm: 5.05, endKm: 5.75, speedKmh: 48, limitKmh: 60, risk15: 0.74, note: 'Approach zone. Limits step down gradually so neighbouring segments never differ by more than 2 steps.' },
  { id: 'S10', startKm: 5.75, endKm: 6.41, speedKmh: 26, limitKmh: 50, risk15: 0.91, note: 'Shock-wave front: speed drops 22 km/h from S09, above the 20 km/h detection trigger.' },
  { id: 'S11', startKm: 6.41, endKm: 7.01, speedKmh: 18, limitKmh: 50, risk15: 0.96, note: 'Incident zone at km 6.9: 2 of 3 right lanes closed during minutes 10–25.' },
  { id: 'S12', startKm: 7.01, endKm: 7.69, speedKmh: 44, limitKmh: 70, risk15: 0.62, note: 'Queue discharge past the bottleneck. Limit capped at 70 km/h: at most 2 steps above S11.' },
  { id: 'S13', startKm: 7.69, endKm: 8.24, speedKmh: 63, limitKmh: 82, risk15: 0.28 },
  { id: 'S14', startKm: 8.24, endKm: 8.84, speedKmh: 70, limitKmh: 82, risk15: 0.12, note: 'Corridor exit towards Söğütözü.' },
]

export type OperatingModeId = 'override' | 'safe' | 'fallback' | 'normal'

export interface OperatingMode {
  id: OperatingModeId
  name: string
  precedence: number
  trigger: string
  behaviour: string
}

/** Ordered by precedence: Override > Safe > Fallback > Normal. */
export const operatingModes: OperatingMode[] = [
  {
    id: 'override',
    name: 'Override',
    precedence: 1,
    trigger: 'An authorised operator issues a manual command from the dashboard (Accept / Reject / Override).',
    behaviour: 'Operator decisions take precedence over every automated proposal. Each action is logged for traceability.',
  },
  {
    id: 'safe',
    name: 'Safe',
    precedence: 2,
    trigger: 'Stale or missing input data, invalid model output or a component fault is detected.',
    behaviour: 'Automated adjustments are suspended, limits are held at a conservative, legally valid state and the operator is alerted.',
  },
  {
    id: 'fallback',
    name: 'Fallback',
    precedence: 3,
    trigger: 'The MARL policy is unavailable or its proposals are repeatedly rejected by the safety filter.',
    behaviour: 'The rule-based controller validated in the prototype takes over the 30 s control loop.',
  },
  {
    id: 'normal',
    name: 'Normal',
    precedence: 4,
    trigger: 'Inputs are healthy and the MARL controller is available.',
    behaviour: 'Segment agents propose limits every 30 s from GNN forecasts; every proposal passes the safety filter first.',
  },
]

export interface SafetyRule {
  title: string
  description: string
  ref?: string
}

export const safetyFilterRange = 'NFR-8 – NFR-14'

export const safetyRules: SafetyRule[] = [
  {
    title: 'Legal ceiling',
    description: 'Never exceed the legal 82 km/h limit; only the discrete set {50, 60, 70, 82} km/h can be posted.',
  },
  {
    title: 'Bounded reduction',
    description: 'At most a 20 km/h drop per control step, so 82 → 70 km/h acts as the gentle first warning.',
  },
  {
    title: 'Bounded increase',
    description: 'Limits are raised by at most one discrete step per control step.',
  },
  {
    title: 'Spatial gradient',
    description: 'A segment may differ from its downstream neighbour by at most 2 discrete steps.',
  },
  {
    title: 'Anti-oscillation',
    description: 'Hold a reduced limit for 2 control steps before raising it; at most 2 direction reversals per 5 minutes.',
    ref: 'NFR-13',
  },
  {
    title: 'Controlled release',
    description: 'After the incident clears, limits are released step by step back to the legal limit.',
    ref: 'NFR-14',
  },
]

export interface DriverProfile {
  id: 'compliant' | 'impatient'
  name: string
  summary: string
  params: { label: string; value: string }[]
  traits: string[]
}

export const driverProfiles: DriverProfile[] = [
  {
    id: 'compliant',
    name: 'Compliant',
    summary: 'Follows posted limits and keeps safe headways.',
    params: [
      { label: 'speedFactor', value: '1.0' },
      { label: 'tau', value: '1.2 s' },
      { label: 'minGap', value: '2.5 m' },
    ],
    traits: ['Respects variable speed limits', 'Cooperative lane changing'],
  },
  {
    id: 'impatient',
    name: 'Impatient',
    summary: 'Exceeds limits, follows closely and weaves through traffic.',
    params: [
      { label: 'speedFactor', value: '1.15' },
      { label: 'tau', value: '0.6 s' },
      { label: 'minGap', value: '1.5 m' },
    ],
    traits: ['Aggressive lane changes', 'Right-side overtaking'],
  },
]

export const truckFlow = '150 veh/h'
