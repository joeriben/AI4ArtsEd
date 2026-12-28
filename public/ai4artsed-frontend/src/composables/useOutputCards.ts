import { ref } from 'vue'
import { getOutputCards, type OutputCard } from '@/services/api'
import { localized } from '@/i18n'
import type { ChipInfo } from '@/components/ChipSelect.vue'
import type { RunChoices } from '@/lib/runChoices'
import { useModelRegister, type Translate } from '@/composables/useModelRegister'

/**
 * What the card beside an output config says: the model's full name, its
 * quality and its speed in five stars each, and the estimated time of the
 * generation (the output chunk's own step, without the steps before it). The t2x
 * page showed exactly these four on its model bubbles until it was removed;
 * the Flow's model choice shows them again.
 *
 * The values are the output chunk's (`GET /api/schema/output-cards`). The
 * scale of the quality rating, and who set which value, stand in
 * docs/QUALITAETSSTUFEN_MODELLE.md. Speed and time are not ratings: both
 * follow from the chunk's estimated duration, reckoned as the t2x page did.
 * Where the chunk gives no duration, 0, or one that does not read as a number,
 * the card shows neither; t2x showed three stars or five and "~1 sec" there.
 *
 * Each config is asked for once and kept for the life of the browser tab: the
 * values stand in files that change with a commit, not while a tab is open. A
 * question that fails is forgotten, so the next one asks again; a config the
 * server leaves out is not asked for again before a reload.
 */

const cards = ref<Record<string, OutputCard>>({})
const register = useModelRegister()
const asked = new Set<string>()

/** Asks for the cards of those configs that have not been asked for yet. */
function ensure(ids: string[]): void {
  const open = [...new Set(ids.filter((id) => id && !asked.has(id)))]
  if (!open.length) return
  open.forEach((id) => asked.add(id))
  getOutputCards(open)
    .then((got) => {
      cards.value = { ...cards.value, ...got }
    })
    .catch(() => open.forEach((id) => asked.delete(id)))
}

/** The figures of '10-30', '10–30' or '12': the first two numbers in it. */
function figures(d: OutputCard['estimated_duration_seconds']): number[] {
  if (d === null || d === undefined) return []
  return (String(d).match(/\d+(?:\.\d+)?/g) ?? []).slice(0, 2).map(Number)
}

/** The lower bound of a range, or the single figure. None for a lone 0: a
    chunk that runs no model of its own (the two code configs) says 0, and the
    language model that writes the code takes far longer than that. */
function lowerSeconds(d: OutputCard['estimated_duration_seconds']): number | null {
  const f = figures(d)
  const last = f[f.length - 1]
  return last !== undefined && last > 0 ? (f[0] ?? null) : null
}

/** floor((90 - s) / 18) + 1, held to 1..5: five stars up to 18 s, one from
    73 s. The t2x page's line. */
function speedFrom(seconds: number): number {
  return Math.max(1, Math.min(5, Math.floor((90 - seconds) / 18) + 1))
}

/**
 * The estimated time of the generation. A range stands with its two figures
 * as the chunk gives them; a single figure gets the time the weights take to
 * load on top, about a second per GB of the
 * VRAM the chunk names, and shown as a range once that is more than two
 * seconds: the t2x page's reckoning, except that a figure without a VRAM value
 * stands as it is, where t2x showed "~1".
 */
function secondsText(c: OutputCard): string | undefined {
  const d = c.estimated_duration_seconds
  if (lowerSeconds(d) === null) return undefined
  const [first, second] = figures(d)
  if (second !== undefined) return `${first}-${second}`
  const base = Math.round(first ?? 0)
  const load = Math.max(2, Math.round((c.gpu_vram_mb ?? 0) / 1000))
  return load > 2 ? `${base}-${base + load}` : String(base)
}

/** The card of a config, or nothing where there is none (a reading frame is no
    output config).

    Since 2026-12-01 it carries what the model register says of the model the
    config runs (`useModelRegister.infoFor`): maker and year, the step of
    openness, and the button to the model's profile, with `roleId` the role the
    model takes at the place the card stands. `t` turns the step into the
    reader's word; without it the card is the chunk's alone.

    Where the chunk's values have not come, the register's card stands under the
    register's name (since 2026-12-23). Until then nothing stood there, and the
    platform's layer read the short name in the list instead: 'Stable Diffusion'
    opened the card of the whole series, its neighbour that of its model. */
function infoFor(id: string, locale: string, t?: Translate, roleId?: string | null): ChipInfo | undefined {
  const c = cards.value[id]
  const name = c ? localized(c.name, locale) : register.nameOf(id)
  const facts = t && name ? register.infoFor(id, name, t, roleId) : undefined
  if (!c) return facts
  const s = lowerSeconds(c.estimated_duration_seconds)
  // The two code configs are named after what they write; which model writes it
  // is this installation's setting, and its name stands before its maker.
  const written = register.profiles.value.aliases[id]?.startsWith('@') ? register.nameOf(id) : ''
  return {
    name,
    line: [written, facts?.line].filter(Boolean).join(' · ') || undefined,
    mark: facts?.mark,
    stars: {
      quality: c.quality_rating ?? undefined,
      speed: s === null ? undefined : speedFrom(s),
    },
    seconds: secondsText(c),
    modelKey: facts?.modelKey,
    roleId: facts?.roleId,
  }
}

/** The values a run of this config may be set to, null for none. */
function choicesOf(id: string): RunChoices | null {
  return cards.value[id]?.choices ?? null
}

export function useOutputCards() {
  return { ensure, infoFor, choicesOf }
}
