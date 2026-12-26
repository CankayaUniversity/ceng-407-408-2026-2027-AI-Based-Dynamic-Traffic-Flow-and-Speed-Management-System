export interface SimulationCategory {
  number: number
  title: string
  /** Planned scenarios that are finished (x.1 to x.n); variants are extra. */
  scenarios: number
  runs: number
  finding: string
}

/** Finished simulation categories. Source: simulation/sumo-eskisehir-road/README.md and website/README.md. */
export const finishedCategories: SimulationCategory[] = [
  {
    number: 1,
    title: 'Main road',
    scenarios: 7,
    runs: 94,
    finding: 'In busy mixed traffic, sudden braking starts waves that travel backwards at about 18\u00a0km/h.',
  },
  {
    number: 2,
    title: 'Accidents',
    scenarios: 6,
    runs: 210,
    finding: 'A crash in the middle lane in heavy traffic builds a queue of 7.6\u00a0km.',
  },
  {
    number: 3,
    title: 'Junctions and side roads',
    scenarios: 6,
    runs: 205,
    finding: 'Heavy inflow from the side roads lowers the mean speed from 80 to 12\u00a0km/h.',
  },
  {
    number: 4,
    title: 'Ramps, weaving and lane drops',
    scenarios: 6,
    runs: 238,
    finding: 'Losing one of three lanes over 500 m makes the jammed road grow from 0.6 to 2.5\u00a0km.',
  },
  {
    number: 5,
    title: 'Demand that changes over time',
    scenarios: 5,
    runs: 236,
    finding: 'The same number of vehicles in an evening peak raises the mean delay from 15 to 68\u00a0s.',
  },
]

export const plannedCategories: { number: number; title: string }[] = [
  { number: 6, title: 'Heavy vehicles and rain' },
  { number: 7, title: 'Sensor failures and delays' },
  { number: 8, title: 'Combined events' },
  { number: 9, title: 'Speed-control variants' },
  { number: 10, title: 'Vehicle diversity' },
]

const sum = (key: 'runs' | 'scenarios') => finishedCategories.reduce((total, category) => total + category[key], 0)

export const totalRuns = sum('runs')
export const finishedScenarios = sum('scenarios')
export const plannedScenarios = 78
