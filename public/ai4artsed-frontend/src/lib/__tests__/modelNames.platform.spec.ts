/**
 * Every model's name the platform prints IS a name the models layer holds.
 *
 * The card opens at any name the layer knows (components/ModelNameLayer.vue).
 * A name it does not know would stand there without one, and nothing on the
 * page would say so. So the names are read here from where they come from --
 * the output configs, the local models, the providers' lists, the presets of
 * the settings, the files a run reports, the lists in the code -- and one the
 * layer does not recognise fails: it needs its entry in docs/ssot/models.yaml
 * (a variant, or an alias of one). Runs before a commit that touches any of
 * these sources (scripts/git-hooks/pre-commit, gate 14).
 */
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { modelLabelOf, type ModelFacts } from '@/composables/useModelRegister'
import { buildModelNames } from '@/lib/modelNames'

const ROOT = resolve(__dirname, '../../../../..')
const SRC = resolve(__dirname, '../..')
const json = (path: string) => JSON.parse(readFileSync(join(ROOT, path), 'utf8'))

const profiles = json('devserver/my_app/knowledge/model_profiles.json')
const register: Record<string, ModelFacts> = json('devserver/config/model_register.json').models
/** Without the names of whole series: 'Qwen 9' is no model the layer holds
 *  because it holds the series Qwen. */
const index = buildModelNames(profiles.variants, profiles.aliases, register)

/** The configs named after an instrument or after what a language model writes:
 *  their names are no model's, and the card hangs on the config's id. */
const NO_MODEL_NAME = /^(attention_cartography|composable_diffusion|concept_algebra|denoising_archaeology|feature_probing|surrealization|p5js_code|tonejs_code)/

/** 'Stable Diffusion' alone is a family of many models and no name of one. The
 *  Flow calls SD 3.5 by it, and there the card hangs on the config's id
 *  (components/FlowBubbles.vue, `crModelCard` in views/x2x_flow.vue). */
const CARD_BY_ID = new Set(['Stable Diffusion'])

function knows(id: string): boolean {
  const bare = id.split('/').pop()!
  return [id, bare].some(k => k in profiles.variants || k in profiles.aliases)
}

/** Every string under a value that reads like a model id of a provider. */
function idsIn(value: unknown, found = new Set<string>()): Set<string> {
  if (typeof value === 'string') {
    if (/^[\w.-]+(\/[\w.:~-]+)+$/.test(value.split(' ')[0]!) && !value.startsWith('http')) found.add(value.split(' ')[0]!)
  } else if (Array.isArray(value)) value.forEach(v => idsIn(v, found))
  else if (value && typeof value === 'object') {
    for (const [k, v] of Object.entries(value)) if (!k.startsWith('_')) idsIn(v, found)
  }
  return found
}

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name)
    if (statSync(path).isDirectory()) return name === '__tests__' ? [] : files(path)
    return /\.(vue|ts)$/.test(name) ? [path] : []
  })
}

const OUTPUT = 'devserver/schemas/configs/output'
const configs = readdirSync(join(ROOT, OUTPUT)).filter(f => f.endsWith('.json'))
  .map(f => ({ id: f.slice(0, -5), config: json(`${OUTPUT}/${f}`) }))

describe('every model name of the platform opens a card', () => {
  it.each(configs)('the output config $id', ({ id, config }) => {
    expect(knows(id)).toBe(true)
    if (NO_MODEL_NAME.test(id)) return
    const names = [config.meta?.display_name, ...Object.values(config.name ?? {})]
      .filter((n): n is string => typeof n === 'string')
    // The German and the English name; a name in another script is the same model's.
    expect(names.slice(0, 3).filter(n => !index.hits(n).length)).toEqual([])
    if (config.meta?.model_file) expect(index.hits(config.meta.model_file)).not.toEqual([])
  })

  it('the local models, by alias and by repository', () => {
    const local = json('devserver/config/local_llm_weights.json').models
    const names = Object.entries<{ repo: string }>(local).flatMap(([alias, m]) => [alias, m.repo])
    expect(names.filter(n => !knows(n) || !index.hits(n).length)).toEqual([])
  })

  it('the presets of the settings and the lists of the providers', () => {
    const ids = [
      ...idsIn(json('devserver/hardware_matrix.defaults.json')),
      ...Object.keys(register),
    ]
    expect(ids.filter(id => !knows(id))).toEqual([])
    const sent = json('devserver/config/model_providers.json')
    const providerIds = new Set<string>()
    for (const block of ['reach', 'declared']) {
      for (const entry of Object.values<Record<string, unknown>>(sent[block] ?? {})) {
        for (const [k, v] of Object.entries(entry)) {
          if (!k.startsWith('_') && typeof v === 'string' && !/^\d{4}-/.test(v)) providerIds.add(v)
        }
      }
    }
    expect([...providerIds].filter(id => !knows(id))).toEqual([])
  })

  it('the line a list offers a model under, which leads to that very model', () => {
    const astray: string[] = []
    for (const [key, facts] of Object.entries(register)) {
      if (!facts.name) continue
      for (const locale of ['en', 'de', 'ar', 'zh-hant']) {
        const line = modelLabelOf(facts, facts.name, locale)
        const keys = index.hits(line)[0]?.keys ?? []
        if (!keys.includes(key)) astray.push(`${line} -> ${keys.join(', ') || 'nothing'}, not ${key}`)
      }
    }
    expect(astray).toEqual([])
  })

  it('the models a surface lists in its own code', () => {
    const unknown: string[] = []
    for (const path of files(SRC)) {
      const text = readFileSync(path, 'utf8')
      for (const m of text.matchAll(/\bid:\s*'([\w./:-]+)',\s*label:\s*'([^']+)'/g)) {
        const label = m[2]!.replace(/\\n/g, ' ')
        if (!knows(m[1]!) || NO_MODEL_NAME.test(m[1]!) || CARD_BY_ID.has(label)) continue
        if (!index.hits(label).length) unknown.push(`${path}: ${label}`)
      }
    }
    expect(unknown).toEqual([])
  })
})
