import type { OutputLimits } from '@/stores/labAuth'

/**
 * What the model chip of the Flow offers: the shape, the size and the length of
 * what a model makes (project lead, 2026-12-23: „eine Liste mit Parametern die
 * gewählt werdne können / < 1:1 > / < 1k >“).
 *
 * The steps come with the model's card (`GET /api/schema/output-cards`,
 * devserver/my_app/services/run_choices.py) and are held here to the course
 * leader's limits. A value that stands at the model's own is not sent, so an
 * untouched run is the run the model always made.
 */

export type ChoiceName = 'ratio' | 'size' | 'seconds'
/** Null where the model has no value of its own: the shape of the first
 *  picture, the length the prompt asks for. */
export type ChoiceValue = string | number | null
export interface ChoiceSteps {
  steps: ChoiceValue[]
  default: ChoiceValue
  /** The sound may end before it. */
  longest?: boolean
  /** The longest at a size, where the model cannot do every length at each. */
  up_to?: Record<string, number>
}
export type RunChoices = Partial<Record<ChoiceName, ChoiceSteps>>
export type Chosen = Partial<Record<ChoiceName, ChoiceValue>>
export interface ChoiceRow extends ChoiceSteps {
  name: ChoiceName
  value: ChoiceValue
}
/** The values as a run sends them (`GenerationParams`). */
export interface SentChoices {
  aspect_ratio?: string
  size?: string
  seconds?: number
}

/** The sizes, from the smallest up (devserver/my_app/lab/output_limits.py). */
export const SIZES = { image: ['1k', '1.5k', '2k'], video: ['480p', '720p'] } as const
/** Without a course leader: what a new account starts with. */
const DEFAULT_LIMITS: OutputLimits = { image: '2k', video: '480p', seconds: false }

/** What is made with these choices. Each kind keeps its own chosen values. */
export function kindOf(choices: RunChoices): 'image' | 'video' | 'sound' {
  const size = choices.size?.steps[0]
  if (size === undefined) return 'sound'
  return (SIZES.video as readonly ChoiceValue[]).includes(size) ? 'video' : 'image'
}

/** The rows of the list: every value with more than one step to choose from. */
export function rowsOf(choices: RunChoices | null, chosen: Chosen, limits: OutputLimits | null): ChoiceRow[] {
  if (!choices) return []
  const held = limits ?? DEFAULT_LIMITS
  const kind = kindOf(choices)
  const rows: ChoiceRow[] = []
  for (const name of ['ratio', 'size', 'seconds'] as const) {
    const choice = choices[name]
    if (!choice || (name === 'seconds' && !held.seconds)) continue
    let steps = choice.steps
    if (name === 'size' && kind !== 'sound') {
      const sizes: readonly ChoiceValue[] = SIZES[kind]
      steps = steps.filter((step) => sizes.indexOf(step) <= sizes.indexOf(held[kind]))
    }
    if (name === 'seconds') {
      const most = choice.up_to?.[String(rows.find((row) => row.name === 'size')?.value ?? choices.size?.default)]
      if (most !== undefined) steps = steps.filter((step) => Number(step) <= most)
    }
    if (choice.default === null) steps = [null, ...steps]
    if (steps.length < 2) continue
    const own = chosen[name]
    rows.push({ ...choice, name, steps, value: own !== undefined && steps.includes(own) ? own : choice.default })
  }
  return rows
}

/** What a run of this model sends: the values that are not the model's own. */
export function sentOf(rows: ChoiceRow[]): SentChoices {
  const field = { ratio: 'aspect_ratio', size: 'size', seconds: 'seconds' } as const
  return Object.fromEntries(rows.filter((row) => row.value !== row.default).map((row) => [field[row.name], row.value]))
}
