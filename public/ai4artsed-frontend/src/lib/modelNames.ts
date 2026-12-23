/**
 * Where a text names a model, and which one.
 *
 * The ground rule of the platform (2026-12-19): no model's name is shown
 * anywhere without the card that says what the model is. The card therefore
 * hangs on the NAME and not on the component that prints it: one layer
 * (`components/ModelNameLayer.vue`, mounted once in App.vue) asks this index
 * about the text under the pointer, in a chart, a list, a status line, an
 * error or a paragraph alike.
 *
 * The names are the models layer's own (docs/ssot/models.yaml, served by
 * GET /api/models/register): each variant's name and key, the register's name,
 * the aliases, and the names of whole series ('Qwen', 'Stable Diffusion'),
 * which stand for their family. An alias with an underscore is the id of an output config
 * ('concept_algebra') and counts only where that id itself is printed; read
 * loosely it would turn the title "Concept Algebra" into a model.
 *
 * One model is written in several ways ('Qwen3 8B', 'Qwen 3 (China 2025) 8.2b',
 * 'qwen3:8b'), so names are compared by their letters and numbers; blanks,
 * hyphens and colons between them do not count. A name that is one plain word
 * ('CLIP', 'Whisper') is also an ordinary word, so it counts only in the
 * capitals it is written in.
 */

export interface NameHit {
  start: number
  end: number
  /** The variants the name can stand for: one where the name or the size after
   *  it decides, several where the text names the generation alone. */
  keys: string[]
}

interface NamedVariant { name?: string; params_b?: number | null }

/** Before a family's id, where a name stands for the family and not for a variant. */
export const FAMILY = 'family:'

const TOKENS = /\p{L}+|\d+(?:\.\d+)*|[^\p{L}\d\s\-_:.\u2011]/gu
const GAP = '[\\s\\-_:.\\u2011]*'

/** A size after the name, with or without the bracket of country and year:
 *  ' 8B', ' E4B', ' (China 2025) 8.2b'. */
const SIZE_AFTER = /^(?:\s*\([^()]*\))?[\s\-_:~>]*E?(\d+(?:[.,]\d+)?)\s?b(?![\p{L}\p{N}])/iu

/** No part of a longer word or number: not 'GPT-4' in 'GPT-4o' or 'GPT-4.1',
 *  where the name of the series still counts. */
const ENDS = '(?![\\p{L}\\p{N}_]|\\.\\d)'

const ONE_WORD = /^\p{L}+$/u

function tokensOf(text: string): string[] {
  return text.toLowerCase().match(TOKENS) ?? []
}

function escaped(s: string): string {
  return s.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&')
}

export interface ModelNameIndex {
  /** Every place in the text that names a model, in order, none overlapping. */
  hits: (text: string) => NameHit[]
}

export function buildModelNames(
  variants: Record<string, NamedVariant>,
  aliases: Record<string, string>,
  facts: Record<string, NamedVariant>,
  families: Record<string, { names?: string[] }> = {},
): ModelNameIndex {
  /** By letters and numbers alone; `spellings` are the ways the parts are cut,
   *  'CommonCanvas' and 'Common Canvas'. */
  const loose = new Map<string, { spellings: Set<string>; keys: Set<string> }>()
  const exact = new Map<string, Set<string>>()
  /** The names that are one plain word, as they are written. */
  const words = new Set<string>()

  function add(name: string | undefined, key: string) {
    if (!name) return
    if (name.includes('_')) {
      const id = name.toLowerCase()
      exact.set(id, (exact.get(id) ?? new Set()).add(key))
      return
    }
    const tokens = tokensOf(name)
    if (!tokens.length) return
    if (ONE_WORD.test(name)) words.add(name)
    const id = tokens.join('')
    const entry = loose.get(id) ?? { spellings: new Set<string>(), keys: new Set<string>() }
    entry.spellings.add(tokens.map(escaped).join(GAP))
    entry.keys.add(key)
    loose.set(id, entry)
  }

  for (const [key, v] of Object.entries(variants)) {
    add(v.name, key)
    add(key, key)
    add(facts[key]?.name, key)
  }
  for (const [alias, target] of Object.entries(aliases)) {
    // An alias of the configured coding model names a config, not a model.
    if (!variants[target]) continue
    add(alias, target)
    if (alias.includes('/')) add(alias.split('/').pop(), target)
  }
  for (const [id, family] of Object.entries(families)) {
    for (const name of family.names ?? []) add(name, FAMILY + id)
  }

  const patterns = [
    ...[...exact.keys()].map(id => ({ length: id.length, source: escaped(id) })),
    ...[...loose].flatMap(([id, { spellings }]) =>
      [...spellings].map(source => ({ length: id.length, source }))),
  ].sort((a, b) => b.length - a.length)

  const any = patterns.length ? new RegExp(`(?:${patterns.map(p => p.source).join('|')})${ENDS}`, 'giu') : null

  function sizeOf(key: string): number | null {
    return variants[key]?.params_b ?? facts[key]?.params_b ?? null
  }

  /** The variant whose size is nearest to the one the text gives. */
  function bySize(keys: string[], size: number): string[] {
    const sized = keys.filter(k => sizeOf(k))
    if (!sized.length) return keys
    const off = (k: string) => Math.abs(sizeOf(k)! - size)
    return [sized.reduce((best, k) => (off(k) < off(best) ? k : best))]
  }

  function hits(text: string): NameHit[] {
    const out: NameHit[] = []
    if (!any || !text) return out
    any.lastIndex = 0
    for (let m = any.exec(text); m; m = any.exec(text)) {
      const start = m.index
      let end = start + m[0].length
      const before = text.slice(Math.max(0, start - 2), start)
      if (/[\p{L}\p{N}_]$/u.test(before)) {
        any.lastIndex = start + 1
        continue
      }
      if (ONE_WORD.test(m[0]) && !words.has(m[0])) continue
      let keys = [...(exact.get(m[0].toLowerCase()) ?? loose.get(tokensOf(m[0]).join(''))?.keys ?? [])]
      const size = SIZE_AFTER.exec(text.slice(end, end + 60))
      if (size) {
        if (keys.length > 1) keys = bySize(keys, Number(size[1]!.replace(',', '.')))
        end += size[0].length
      }
      if (keys.length) out.push({ start, end, keys })
      any.lastIndex = Math.max(end, start + 1)
    }
    return out
  }

  return { hits }
}
