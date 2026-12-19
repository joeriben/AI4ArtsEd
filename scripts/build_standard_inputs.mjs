#!/usr/bin/env node
/**
 * Writes devserver/config/standard_inputs.json: the platform's own inputs, as
 * the server's store of standard outputs recognises them
 * (devserver/my_app/services/standard_outputs.py).
 *
 * Everything in it is read out of the frontend's own sources, so that no list
 * stands twice: the ready-made prompts of src/i18n/*.ts, the closed lists the
 * instruments carry in their views, and the seeds the platform sets.
 *
 *   node scripts/build_standard_inputs.mjs            writes the file
 *   node scripts/build_standard_inputs.mjs --check    exits 1 where it is out of date
 *
 * esbuild comes with the frontend (public/ai4artsed-frontend/node_modules).
 */
import { createRequire } from 'node:module'
import { readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const REPO = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const FRONTEND = join(REPO, 'public/ai4artsed-frontend')
const SRC = join(FRONTEND, 'src')
const OUT = join(REPO, 'devserver/config/standard_inputs.json')
const esbuild = createRequire(join(FRONTEND, 'package.json'))('esbuild')

/** The exports of a TypeScript module that needs nothing of the page. */
async function moduleOf(file) {
  const built = await esbuild.build({
    entryPoints: [file], bundle: true, write: false, format: 'esm', platform: 'neutral',
    logLevel: 'silent', alias: { '@': SRC },
  })
  return import(`data:text/javascript;base64,${Buffer.from(built.outputFiles[0].text).toString('base64')}`)
}

/** The value of a constant a view carries: `const NAME... = [ ... ]` or a number. */
async function constantOf(view, name, prelude = '') {
  const source = readFileSync(join(SRC, view), 'utf8')
  const at = source.search(new RegExp(`^(?:export )?const ${name}\\b[^=]*= `, 'm'))
  if (at < 0) throw new Error(`${view} carries no constant ${name}`)
  const closing = source.slice(at).match(/^\](?: as const)?$/m)
  const oneLine = source.slice(at).match(/^.*$/m)[0]
  const text = /=\s*\[\s*$/.test(oneLine)
    ? source.slice(at, at + closing.index + closing[0].length)
    : oneLine
  const { code } = await esbuild.transform(`${prelude}\n${text.replace(/^export /, '')}\nexport { ${name} }`, { loader: 'ts' })
  return (await import(`data:text/javascript;base64,${Buffer.from(code).toString('base64')}`))[name]
}

const texts = new Set()
const english = {}
const add = (...some) => some.forEach((t) => { if (typeof t === 'string' && t.trim()) texts.add(t.trim()) })

// --- The ready-made prompts, in every language the page speaks.
const LOCALES = readdirSync(join(SRC, 'i18n')).filter((f) => /^[a-z]{2}[A-Za-z]*\.ts$/.test(f) && f !== 'index.ts')
const messages = {}
for (const file of LOCALES) {
  const name = file.replace('.ts', '')
  const loaded = await moduleOf(join(SRC, 'i18n', file))
  messages[name] = loaded[name] ?? loaded.default
  if (!messages[name]?.promptExamples) throw new Error(`${file} exports no messages under ${name}`)
}
const en = messages.en
const at = (tree, path) => path.split('.').reduce((node, key) => node?.[key], tree)
/** One text of en.ts and what stands in its place in the other languages. */
function fromMessages(path) {
  const original = at(en, path)
  if (typeof original !== 'string') throw new Error(`en.ts carries no text at ${path}`)
  for (const tree of Object.values(messages)) {
    const text = at(tree, path)
    if (typeof text !== 'string') continue
    add(text)
    // The ready-made prompts come first, and a wording they share with another
    // list keeps their English.
    english[text.trim()] ??= original
  }
}
for (const id of Object.keys(en.promptExamples.presets)) fromMessages(`promptExamples.presets.${id}`)

// --- Stereotype Analysis: every base line with every reference of its mode,
//     and the line without one. Composed as the view composes them
//     (withReference and article in views/latent_lab/default_census.vue).
const CENSUS = 'views/latent_lab/default_census.vue'
const lines = await constantOf(CENSUS, 'BASE_LINE_DEFS')
const groups = await constantOf(CENSUS, 'CONTEXT_GROUPS')
const article = (term) =>
  /^[aeiou]/i.test(term) && !/^(?:uy|eu|uni|use|usu|ukr|uga|uru|utah|ute\b|one\b|once\b)/i.test(term) ? 'an' : 'a'
const withReference = (base, ref) =>
  base.replace(/(?:\b([Aa])n?(\s+))?\*/g, (_m, a, gap) => {
    if (!a) return ref
    const art = article(ref)
    return (a === 'A' ? art.charAt(0).toUpperCase() + art.slice(1) : art) + gap + ref
  }).replace(/\s{2,}/g, ' ').trim()
const census = []
for (const line of lines) {
  const columns = groups.filter((g) => g.mode === line.mode).flatMap((g) => g.entries)
    .map((entry) => ({ reference: entry, prompt: withReference(line.prompt, entry) }))
  census.push({ id: line.id, mode: line.mode, unmarked: line.unmarked, columns })
  add(line.unmarked, ...columns.map((c) => c.prompt))
}

// --- The pairs, triples and lists the other instruments open on.
const LAB = 'views/latent_lab'
const probing = await constantOf(`${LAB}/feature_probing.vue`, 'PROBING_EN_PAIRS')
const algebra = await constantOf(`${LAB}/concept_algebra.vue`, 'ALGEBRA_EN_TRIPLES')
const composable = await constantOf(`${LAB}/composable_diffusion.vue`, 'COMPOSABLE_DEFS')
const synth = await constantOf(`${LAB}/audio_synth.vue`, 'SYNTH_EN_PAIRS')
const mmaudio = await constantOf(`${LAB}/mmaudio.vue`, 'MMAUDIO_EN_PROMPTS')
const guidance = await constantOf(`${LAB}/imagebind_guidance.vue`, 'GUIDANCE_EN_PROMPTS')
const pairSets = await constantOf(`${LAB}/representation_engineering.vue`, 'PAIR_SETS')
const probes = await constantOf(`${LAB}/representation_engineering.vue`, 'PROBE_DEFS')
probing.forEach((p) => add(p.a, p.b))
algebra.forEach((t) => add(t.a, t.b, t.c))
composable.forEach((c) => { add(...c.enFill); c.keys.forEach(fromMessages) })
synth.forEach((p) => add(p.a, p.b))
mmaudio.forEach((p) => add(p.prompt))
guidance.forEach((p) => add(p.prompt))
pairSets.forEach((s) => add(...s.fill))
probes.forEach((p) => add(p.prompt))
// Encoder Fusion's fields over the sliders; each is one press away.
const fusion = await constantOf('views/surrealizer.vue', 'PRESETS', "const t = () => ''")
const synthOpening = {
  a: await constantOf(`${LAB}/audio_synth.vue`, 'DEFAULT_SYNTH_PROMPT_A'),
  b: await constantOf(`${LAB}/audio_synth.vue`, 'DEFAULT_SYNTH_PROMPT_B'),
}
add(synthOpening.a, synthOpening.b)

// --- The seeds the platform sets.
const standardSeed = await constantOf('composables/useSeedAutomatic.ts', 'STANDARD_SEED')
const mean = await moduleOf(join(SRC, 'lib/standardSeeds.ts'))
const censusSeeds = await constantOf(CENSUS, 'DRAW_SEEDS', `const SEED = ${standardSeed}`)
const WORKBENCH_SEED = 42 // the opening value of the axis (defaultValuesFor, fusion_workbench.vue)
const seeds = [...new Set([standardSeed, ...censusSeeds, WORKBENCH_SEED, ...mean.MEAN_IMAGES_SEEDS])]

// --- The models the surfaces offer, for the prefabrication.
const raster = await moduleOf(join(SRC, 'data/rasterImageModels.ts'))
const meanModels = await constantOf(`${LAB}/mean_images.vue`, 'MODELS')
const languageModels = await constantOf('views/compare/language_comparison.vue', 'OPENING_MODELS')
const lineups = await constantOf('components/ModelPicker.vue', 'PRESETS')

const sorted = (o) => Object.fromEntries(Object.entries(o).sort(([a], [b]) => (a < b ? -1 : 1)))
const out = JSON.stringify({
  _note: 'Built by scripts/build_standard_inputs.mjs from the frontend sources. Not edited by hand.',
  seeds,
  texts: [...texts].sort(),
  english: sorted(english),
  // What scripts/prefabricate_standard_outputs.py walks; the server reads only
  // the three lists above.
  instruments: {
    presets: Object.fromEntries(Object.entries(messages).map(([l, m]) => [l, m.promptExamples.presets])),
    census, census_seeds: censusSeeds, probing, algebra,
    composable: composable.map((c) => ({
      id: c.id, weights: c.weights,
      fills: Object.fromEntries(Object.entries(messages).map(([l, m]) => [l, c.keys.map((k) => at(m, k))])),
      enFill: c.enFill,
    })),
    fusion_settings: fusion.map(({ id, a, b, c, rows, pooled, clip }) => ({ id, a, b, c, rows, pooled, clip })),
    synth, synth_opening: synthOpening, mmaudio, guidance, pair_sets: pairSets, probes,
    standard_seed: standardSeed, workbench_seed: WORKBENCH_SEED, mean_images_seeds: mean.MEAN_IMAGES_SEEDS,
    raster_models: raster.RASTER_IMAGE_MODELS.map((m) => m.id), raster_default: raster.RASTER_IMAGE_MODELS_DEFAULT,
    mean_models: meanModels.map((m) => m.id), language_models: languageModels,
    text_lineups: Object.fromEntries(lineups.map((l) => [l.id, l.members])),
  },
}, null, 1) + '\n'

if (process.argv.includes('--check')) {
  let standing = ''
  try { standing = readFileSync(OUT, 'utf8') } catch { /* not built yet */ }
  if (standing !== out) {
    console.error('devserver/config/standard_inputs.json is out of date: node scripts/build_standard_inputs.mjs')
    process.exit(1)
  }
} else {
  writeFileSync(OUT, out)
  console.log(`${texts.size} texts, ${seeds.length} seeds -> ${OUT}`)
}
