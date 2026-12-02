/**
 * WHICH model ran a step, and WHERE it ran — the platform's one reading of both.
 *
 * The flow drew this first, in three functions private to views/x2x_flow.vue,
 * and the Latent Lab needs the same sentence in its own bar. A second copy is
 * the parallel structure Rule 13 forbids (docs/ELEMENT_STRUCTURE_REGISTRY.md),
 * so the reading moved here and the flow imports it.
 *
 * Two readings, because a model id and a generation's sheet say where they ran
 * in two different ways:
 *
 *  - A LANGUAGE step carries its service in the id itself (`mammouth/glm-5.3`).
 *    The prefix IS the name and is taken verbatim: a prettified spelling would
 *    be one this platform made up, and the name of a service somebody's inputs
 *    are sent to may not be invented here. An id with no prefix keeps the
 *    platform's word for a service it cannot name, because then there is
 *    nothing to name.
 *  - A MODEL THAT RUNS HERE has to be said to run here by whatever hands the
 *    id over, never read out of the id: a repository id
 *    (`stabilityai/stable-diffusion-3.5-medium`) carries its PUBLISHER in
 *    front, which says nothing at all about where the picture was made.
 *
 * `t` is handed in rather than taken from `useI18n()`, the way
 * `generationErrorFor` takes it in useLabRun.ts: these are called from setup
 * and from handlers, and a composable's injection only holds in the first.
 */

export type Translate = (key: string, values?: Record<string, unknown>) => string

/** A model and its place, as two fields: a bar sets them in two tones, a
 *  station band writes them as one line. */
export interface ModelPlace {
  /** What the model is called. */
  name: string
  /** Where it ran. '' where what is known does not say. */
  place: string
  /** The identifier as it arrived, for the hover: unshortened, unprettified. */
  id: string
}

/** The reasoning levels a role may carry after its model id, separated by one
 *  space (`mistral/zai-glm-5-3 low`, #131). The same list as
 *  REASONING_EFFORT_LEVELS in devserver/my_app/services/llm_providers.py. */
export const REASONING_EFFORT_LEVELS = [
  'none', 'minimal', 'low', 'medium', 'high', 'xhigh', 'max',
] as const

/** The model id and the reasoning level written after it. The level belongs to
 *  the role, not to the model: every lookup by model (catalogue, register,
 *  capabilities, matrix) takes `base`. Read the way split_effort reads it in
 *  llm_providers.py: the last space-separated token, if it is a known level
 *  and what stands before it is one id. */
export function splitModelEffort(m: string): { base: string; effort: string | null } {
  const text = (m || '').trim()
  const cut = text.lastIndexOf(' ')
  if (cut > 0) {
    const base = text.slice(0, cut)
    const token = text.slice(cut + 1)
    if (!base.includes(' ') && (REASONING_EFFORT_LEVELS as readonly string[]).includes(token)) {
      return { base, effort: token }
    }
  }
  return { base: m, effort: null }
}

/** The part after the service, which is what the model is called, with the
 *  reasoning level after it where the id carries one. */
export function modelShort(m: string): string {
  const { base, effort } = splitModelEffort(m)
  const short = base.includes('/') ? base.split('/').slice(1).join('/') : base
  return effort ? `${short} ${effort}` : short
}

/** WHO is running this step. */
export function providerOf(m: string, t: Translate): string {
  const { base } = splitModelEffort(m)
  return (base.includes('/') ? base.split('/')[0] : '') || t('x2xFlow.runCloud')
}

/** A language step. Null where no model is named. */
export function llmPlace(m: string, t: Translate): ModelPlace | null {
  if (!m) return null
  return {
    name: modelShort(m),
    place: m.startsWith('local/') ? t('x2xFlow.runLocal') : providerOf(m, t),
    id: m,
  }
}

/** A model that is not running yet, and runs here: the backbone this card
 *  resolves to, before anything has been made with it. */
export function localPlace(m: string, t: Translate): ModelPlace | null {
  if (!m) return null
  return { name: modelShort(m), place: t('x2xFlow.runLocal'), id: m }
}

/** A language step as ONE line — the form the flow's station band writes. */
export function modelLine(m: string, t: Translate): string {
  const p = llmPlace(m, t)
  return p ? `${p.name} · ${p.place}` : ''
}
