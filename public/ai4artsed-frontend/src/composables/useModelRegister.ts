/**
 * What a model IS -- who made it, in what year, how open its weights are, how
 * big it is -- for the card that shows beside a model chip or a model row, and
 * for the one line a native select can carry.
 *
 * ONE register for the whole platform (devserver/config/model_register.json,
 * served at /api/models/register), so the same model says the same thing
 * wherever it is offered. Fetched once per session and kept: it is a file that
 * changes when someone edits it, not while a page is open.
 *
 * A model the register says nothing about gets no card and no placeholder. An
 * unknown fact stays unstated -- it is never filled in from what a model name
 * sounds like.
 */
import { computed, ref } from 'vue'
import type { ChipInfo } from '@/components/ChipSelect.vue'
import { FAMILY, buildModelNames, type NameHit } from '@/lib/modelNames'
import { splitModelEffort } from '@/lib/modelPlace'
import { apiBase } from '@/services/labApi'

/** How open a model is, in three steps rather than two. What a step means is
 *  the register's (`_note` of devserver/config/model_register.json): 'open' is
 *  weights AND training data published, 'weights' is weights downloadable under
 *  a licence, 'closed' is no weights. The words for the steps are Open Source,
 *  Open Weights, Closed Weights (`modelInfo.openness`). */
export type Openness = 'open' | 'weights' | 'closed'

export interface ModelFacts {
  /** The model's own name, without its size (see `modelLabelOf`). */
  name?: string
  maker?: string
  /** The maker's seat: an ISO 3166 code, or '150' (Europe) for a consortium
   *  across European countries. Never a word -- `modelLabelOf` names it. */
  country?: string
  year?: number
  /** The first year of a whole series whose latest is `year`. */
  year_from?: number
  /** For a whole series whose models differ in it, every step it holds. */
  openness?: Openness | Openness[]
  /** Billions. For an image model the image network alone. */
  params_b?: number | null
  /** Where the maker publishes no count: an estimate in billions that others
   *  published, where independent ones agree, its grounds under
   *  `size_estimates` in the register file. It orders the
   *  lists, stands in the line with '~' (`modelLabelOf`) and gives the size
   *  class; it is never a published figure. */
  params_b_estimate?: number | null
  /** 'image' marks an image network, which carries no size class (see `sizeClass`). */
  medium?: 'image'
  source?: string
}

/**
 * The four sizes of a model: Mikro below four gigabytes; Klein up to 32b;
 * Gross up to 90 or 100b, gpt-oss-120b included because it is a mixture of
 * experts; Sehr gross from Mistral Medium or Large upward, which would no
 * longer run on a gaming PC. The words stand in `modelInfo.size`; the
 * thresholds are `sizeClass` below.
 */
export type SizeClass = 'micro' | 'small' | 'large' | 'veryLarge'

/** A translation function, as `useI18n().t` is. The register holds no word of
 *  its own; the caller's `t` turns its steps into the reader's language. */
export type Translate = (key: string, values?: Record<string, unknown>) => string

/** One model family as the route hands it out (`profiles.families`): facts
 *  and bibliographic sources, no sentence. Its texts are the vue-i18n entries
 *  `docs.modelFamilies.<id>_name|_architecture|_purpose|_effects|_sources`,
 *  generated from docs/ssot/models.yaml by devserver/scripts/build_from_ssot.py. */
export interface ProfileFamily {
  maker: string
  country: string
  modality: string
  disclosed: boolean
  consent: 'explicit' | 'partial' | 'none' | 'unknown'
  license: string
  sources: { label: string; url: string }[]
  variants: string[]
  /** How a text names the whole series ('Qwen'). */
  names?: string[]
}

/** One variant of a family (`profiles.variants`). */
export interface ProfileVariant {
  name: string
  year?: number
  openness?: Openness
  params_b?: number | null
  params_b_estimate?: number | null
  vram_gb?: number | null
  source?: string
  /** The key of the variant's note under `docs.modelVariants`, null where it has none. */
  note_key?: string | null
  /** Its own maker, where the family gathers models of several. */
  maker?: string | null
  country?: string | null
  family_id: string
}

/** The models layer as `GET /api/models/register` hands it out under
 *  `profiles` (built from docs/ssot/models.yaml into
 *  devserver/my_app/knowledge/model_profiles.json), language-neutral: every
 *  sentence is read through vue-i18n from the managed `docs.model*` blocks. */
export interface ModelProfiles {
  /** The role ids; a role's texts are `docs.modelRoles.<id>_name|_process|_differences`. */
  roles: string[]
  /** Place id -> slot -> role id; a place with one role names it `default`. */
  place_roles: Record<string, Record<string, string>>
  families: Record<string, ProfileFamily>
  variants: Record<string, ProfileVariant>
  /** An output config or repository id -> the variant it runs, or
   *  `@active_coding_model` where the configured coding model writes. */
  aliases: Record<string, string>
}

/** A variant with its family, in the reader's language. */
export interface ModelProfile {
  key: string
  name: string
  year?: number
  openness?: Openness
  params_b?: number | null
  params_b_estimate?: number | null
  vram_gb?: number | null
  source?: string
  variantNote?: string
  family?: {
    id: string
    title: string
    maker: string
    country: string
    modality: string
    architecture: string
    makerPurpose: string
    documentedEffects: string
    disclosed: boolean
    consent: 'explicit' | 'partial' | 'none' | 'unknown'
    license: string
    sourcesShort: string
    sources: { label: string; url: string }[]
  }
}

/** A role in the reader's language. */
export interface ModelRole {
  id: string
  label: string
  whatHappens: string
  whatDiffers: string
}

const ACTIVE_CODING_MODEL = '@active_coding_model'

/** The dialogue and coding roles a surface names its configured model by. */
export type ConfiguredSlot = 'together' | 'contesting' | 'coding' | 'help'

const facts = ref<Record<string, ModelFacts>>({})
const profiles = ref<ModelProfiles>({ roles: [], place_roles: {}, families: {}, variants: {}, aliases: {} })
const lineups = ref<Record<string, string[]>>({})
/** Each family's places, from the weakest to the strongest, as bare names; a
 *  place that is a list holds models that stand level (`families` in the
 *  register; since 2026-11-24). */
const families = ref<Record<string, (string | string[])[]>>({})
/** The model ids this installation is configured to run each role on, '' where
 *  unset (`configured` of GET /api/models/register), so a surface can name its
 *  model before the first turn. */
const configured = ref<Record<ConfiguredSlot, string>>({ together: '', contesting: '', coding: '', help: '' })
let asked: Promise<void> | null = null

const names = computed(() =>
  buildModelNames(profiles.value.variants, profiles.value.aliases, facts.value, profiles.value.families),
)

/** Every place in a text that names a model the register holds
 *  (`lib/modelNames.ts`); none while the register has not arrived. */
export function modelNamesIn(text: string): NameHit[] {
  return names.value.hits(text)
}

/** Everything after the last slash -- the key the register is written in.
 *  A cloud id carries its provider, a local one carries none, and a config id
 *  is already bare; taking the last segment answers all three without a list of
 *  providers to keep current. */
export function bareName(modelId: string): string {
  const { base } = splitModelEffort(modelId || '')
  return base.split('/').pop() || ''
}

async function load(): Promise<void> {
  try {
    const res = await fetch(`${apiBase()}/api/models/register`)
    if (!res.ok) throw new Error(`${res.status}`)
    const data = await res.json()
    facts.value = data.models || {}
    lineups.value = data.lineups || {}
    families.value = data.families || {}
    const c = data.configured || {}
    configured.value = {
      together: c.together || '',
      contesting: c.contesting || '',
      coding: c.coding || '',
      help: c.help || '',
    }
    const p = data.profiles || {}
    profiles.value = {
      roles: Array.isArray(p.roles) ? p.roles : [],
      place_roles: p.place_roles || {},
      families: p.families || {},
      variants: p.variants || {},
      aliases: p.aliases || {},
    }
  } catch {
    // Then there are no cards. The chips stand as they did. A failed answer
    // is not kept: the next one to ask asks again, or a ready-made workflow
    // opened after one bad moment would find its lineup empty for the rest of
    // the session.
    asked = null
  }
}

/**
 * The register's answer, for a caller that has to wait for it rather than
 * redraw when it arrives: a ready-made Canvas workflow fills its lineup's
 * places once, when it is opened (lib/canvasPresets.ts).
 */
export function registerLoaded(): Promise<void> {
  if (!asked) asked = load()
  return asked
}

/**
 * The models a lineup reaches on THIS installation, as ids of the list it is
 * given, in the order the register names them — that order is the lineup's
 * argument, so it is kept. A member the list does not hold, or holds as
 * unavailable, is left out rather than replaced.
 *
 * It was `membersOf` in views/latent_lab/interception_models.vue until the
 * Canvas's Language Model Comparison had to fill the same places from the
 * same lineup (docs/ELEMENT_STRUCTURE_REGISTRY.md).
 */
export function lineupMembers(
  id: string,
  models: readonly { id: string; register: string; available: boolean }[],
): string[] {
  return (lineups.value[id] || [])
    .map(bare => models.find(m => m.available && m.register === bare))
    .filter((m): m is { id: string; register: string; available: boolean } => !!m)
    .map(m => m.id)
}

/**
 * The lineup a surface opens on: the one it names where this installation
 * reaches any of it, else the first of `among` that it does reach, '' where
 * none. Which models a lineup reaches follows the provider the settings
 * choose (useChatModels.chosenModels), and one that reaches nothing of the
 * named lineup would open the surface on no model at all. Interception across
 * Models opens on it, and so does its ready-made workflow on the Canvas.
 */
export function fillableLineup(
  preferred: string,
  models: readonly { id: string; register: string; available: boolean }[],
  among: readonly string[] = Object.keys(lineups.value),
): string {
  return [preferred, ...among.filter(id => id !== preferred)]
    .find(id => lineupMembers(id, models).length) || ''
}

/** The three steps of openness as the card marks them: full, partial, none. */
const MARK_LEVEL: Record<Openness, 'full' | 'partial' | 'none'> = {
  open: 'full',
  weights: 'partial',
  closed: 'none',
}

/**
 * The trailing brackets a list puts after a model's name to say which service
 * it reaches -- '(local)', '(OpenRouter)', '(Lokal)'. That is not a fact about
 * the model, and the lists no longer show it (`modelLabelOf`).
 */
const SERVICE_SUFFIX = / \([^()]*\)$/

const regionNames = new Map<string, Intl.DisplayNames | null>()

/**
 * The countries the register names, in the platform's ten languages
 * (i18n/index.ts): CLDR's short form, read off Node's full ICU (CLDR 47 and 48
 * agree). Fixed here rather than asked of the browser, because each browser
 * ships its own copy of that data and changes it: Safari names China
 * 'China, Festland', and Chrome has no name for Europe -- the UN region code
 * 150, for a maker that is a consortium across countries -- and hands the code
 * back. A country the register gains is asked of the browser until it stands
 * here (modelLabel.spec.ts checks the register against this table).
 */
export const COUNTRY_NAMES: Record<string, Record<string, string>> = {
  CH: { ar: 'سويسرا', bg: 'Швейцария', de: 'Schweiz', en: 'Switzerland', es: 'Suiza', fr: 'Suisse', he: 'שווייץ', ko: '스위스', tr: 'İsviçre', uk: 'Швейцарія', 'zh-hant': '瑞士' },
  CN: { ar: 'الصين', bg: 'Китай', de: 'China', en: 'China', es: 'China', fr: 'Chine', he: 'סין', ko: '중국', tr: 'Çin', uk: 'Китай', 'zh-hant': '中國' },
  FR: { ar: 'فرنسا', bg: 'Франция', de: 'Frankreich', en: 'France', es: 'Francia', fr: 'France', he: 'צרפת', ko: '프랑스', tr: 'Fransa', uk: 'Франція', 'zh-hant': '法國' },
  US: { ar: 'الولايات المتحدة', bg: 'САЩ', de: 'USA', en: 'US', es: 'EE. UU.', fr: 'É.-U.', he: 'ארה״ב', ko: '미국', tr: 'ABD', uk: 'США', 'zh-hant': '美國' },
  '150': { ar: 'أوروبا', bg: 'Европа', de: 'Europa', en: 'Europe', es: 'Europa', fr: 'Europe', he: 'אירופה', ko: '유럽', tr: 'Avrupa', uk: 'Європа', 'zh-hant': '歐洲' },
}

/** The country in the reader's language, in its short form ('USA', 'China'). */
export function countryName(code: string, locale: string): string {
  const fixed = COUNTRY_NAMES[code]?.[locale] ?? COUNTRY_NAMES[code]?.[locale.split('-')[0]!]
  if (fixed) return fixed
  let names = regionNames.get(locale)
  if (names === undefined) {
    try {
      names = new Intl.DisplayNames([locale], { type: 'region', style: 'short' })
    } catch {
      names = null
    }
    regionNames.set(locale, names)
  }
  let named = ''
  try {
    named = names?.of(code) || ''
  } catch {
    named = ''
  }
  return named || code
}

/**
 * Whether a model runs on this platform's own machines: the platform routes an
 * id that begins 'local/' there and every other to a provider
 * (devserver chat_routes).
 */
export function isLocalModel(id: string): boolean {
  return id.startsWith('local/')
}

/** The size a list orders by: the published count, else the estimate. */
function orderSize(f: ModelFacts | undefined): number | null {
  if (f?.params_b && f.params_b > 0) return f.params_b
  if (f?.params_b_estimate && f.params_b_estimate > 0) return f.params_b_estimate
  return null
}

/**
 * The line a list of language models offers a model under, the same in every
 * instrument of the Latent Lab and every Canvas module (2026-10-27): its name,
 * its maker's country and its year, its size -- 'Qwen 3.8 (China 2026) 27b',
 * 'GPT-4o (USA 2024) ~200b', 'Claude Sonnet 5.5 (USA 2026) >1000b'. Where the
 * maker publishes no count, an estimate the register records stands, marked
 * with a '~' (2026-10-29); a closed model with neither stands as '>1000b', as the
 * scheme was given; any other model without a count shows no size. The provider is not in it, and neither is what is
 * recorded about its data path: the lists offer the models of the one provider
 * the settings choose, and the settings show that provider and its record.
 *
 * `label` stands where the register holds no entry or no name.
 */
export function modelLabelOf(f: ModelFacts | undefined, label: string, locale: string): string {
  if (!f) return label
  const origin = [f.country ? countryName(f.country, locale) : '', f.year ? String(f.year) : '']
    .filter(Boolean).join(' ')
  const n = f.params_b
  const guess = f.params_b_estimate
  const digits = (x: number) =>
    new Intl.NumberFormat(locale, { maximumFractionDigits: 1, useGrouping: false }).format(x)
  let size = ''
  if (n !== null && n !== undefined && n > 0) {
    size = `${digits(n)}b`
  } else if (guess !== null && guess !== undefined && guess > 0) {
    // An estimate is marked as one.
    size = `~${digits(guess)}b`
  } else if (f.openness === 'closed') {
    size = '>1000b'
  }
  return [f.name || label, origin ? `(${origin})` : '', size].filter(Boolean).join(' ')
}

/**
 * The size class, read off the parameter count at four bits per weight: half
 * a byte each, so gigabytes = billions / 2. The thresholds are set so that
 * the reference examples of each class fall where its name puts them: under
 * 4 GB is micro; up to 16 GB (32 B) is small; up to 64 GB is large, where a
 * 100 B dense model and gpt-oss-120b (120 B, mixture-of-experts) both land;
 * above that is very large (Mistral Large 3 at 675 B). Where no count is
 * published, the register's estimate is read (`params_b_estimate`), as the
 * line and the order of a list read it. A closed model with neither is very
 * large by rule, not by a reading of a figure. Any other model with neither
 * has no class, because a guess would read as a fact.
 *
 * The thresholds are a language-model scale: every reference example is a
 * language model, and small reaches to 32 B. An image network is a
 * different field, where 8 B is the top of it, and read on this scale the
 * platform's largest open image model stood there as „SD 3.5 Large ·
 * small“. So an image network carries its count alone, no class; the rule
 * for a closed model without a published count holds for it as for any
 * other.
 */
export function sizeClass(
  f: Pick<ModelFacts, 'params_b' | 'params_b_estimate' | 'openness' | 'medium'> | undefined,
): SizeClass | undefined {
  if (!f) return undefined
  const paramsB = f.params_b ?? f.params_b_estimate
  if (paramsB === null || paramsB === undefined || !(paramsB >= 0)) {
    return f.openness === 'closed' ? 'veryLarge' : undefined
  }
  if (f.medium === 'image') return undefined
  const gb = paramsB / 2
  if (gb < 4) return 'micro'
  if (gb <= 16) return 'small'
  if (gb <= 64) return 'large'
  return 'veryLarge'
}

/** The model id this installation runs a role on, '' where unset or while the
 *  register has not arrived. */
export function configuredModel(slot: ConfiguredSlot): string {
  return configured.value[slot] || ''
}

/**
 * The variant of the models layer an id stands for: a variant key itself
 * ('sd35_large', 'qwen3:4b'), an alias (an output config such as
 * 'flux2_diffusers', a repository id), or either behind a provider route
 * ('local/qwen3:4b', 'mammouth/...'). An alias that names
 * `@active_coding_model` stands for the coding model the caller passes, else
 * for the one this installation is configured with (`configuredModel('coding')`),
 * and for nothing where neither is known. Null where the layer holds no such model.
 */
export function resolveVariantKey(
  idOrConfig: string | null | undefined,
  activeCodingModel?: string | null,
): string | null {
  if (!idOrConfig) return null
  const { variants, aliases } = profiles.value
  for (const key of [idOrConfig, bareName(idOrConfig)]) {
    if (!key) continue
    if (variants[key]) return key
    const target = aliases[key]
    if (target === ACTIVE_CODING_MODEL) {
      const coding = activeCodingModel || configured.value.coding
      return coding && coding !== idOrConfig ? resolveVariantKey(coding) : null
    }
    if (target && variants[target]) return target
  }
  return null
}

/** The family a name of a whole series stands for ('family:qwen_llm'), or null. */
function familyId(id: string | null | undefined): string | null {
  if (!id?.startsWith(FAMILY)) return null
  const family = id.slice(FAMILY.length)
  return profiles.value.families[family] ? family : null
}

/** Whether the models layer has a profile to open for this id. */
export function holdsProfile(id: string | null | undefined, activeCodingModel?: string | null): boolean {
  return !!familyId(id) || !!resolveVariantKey(id, activeCodingModel)
}

/** Who made a variant, and where: its own entry, else its family's. */
function makerOf(v: ProfileVariant, f: ProfileFamily | undefined): { maker: string; country: string } {
  return v.maker
    ? { maker: v.maker, country: v.country ?? '' }
    : { maker: f?.maker ?? '', country: f?.country ?? '' }
}

/** The variant and its family, in the reader's language (`t` reads the
 *  `docs.model*` entries); for a whole series the family alone; or null. */
export function profileFor(
  idOrConfig: string | null | undefined,
  t: Translate,
  activeCodingModel?: string | null,
): ModelProfile | null {
  const series = familyId(idOrConfig)
  if (series) {
    const f = profiles.value.families[series]!
    return {
      key: idOrConfig!,
      name: t(`docs.modelFamilies.${series}_name`),
      family: familyTexts(series, f, f, t),
    }
  }
  const key = resolveVariantKey(idOrConfig, activeCodingModel)
  if (!key) return null
  const v = profiles.value.variants[key]!
  const f = profiles.value.families[v.family_id]
  const out: ModelProfile = {
    key,
    name: v.name,
    year: v.year,
    openness: v.openness,
    params_b: v.params_b,
    params_b_estimate: v.params_b_estimate,
    vram_gb: v.vram_gb,
    source: v.source,
    variantNote: v.note_key ? t(`docs.modelVariants.${v.note_key}`) : undefined,
  }
  if (f) out.family = familyTexts(v.family_id, f, makerOf(v, f), t)
  return out
}

function familyTexts(
  id: string,
  f: ProfileFamily,
  by: { maker: string; country: string },
  t: Translate,
): ModelProfile['family'] {
  const fam = `docs.modelFamilies.${id}`
  return {
    id,
    title: t(`${fam}_name`),
    maker: by.maker,
    country: by.country,
    modality: f.modality,
    architecture: t(`${fam}_architecture`),
    makerPurpose: t(`${fam}_purpose`),
    documentedEffects: t(`${fam}_effects`),
    disclosed: f.disclosed === true,
    consent: f.consent ?? 'unknown',
    license: f.license ?? '',
    sourcesShort: t(`${fam}_sources`),
    sources: f.sources || [],
  }
}

/** A role of the models layer in the reader's language (`docs.modelRoles`), or null. */
export function roleFor(roleId: string | null | undefined, t: Translate): ModelRole | null {
  if (!roleId || !profiles.value.roles.includes(roleId)) return null
  return {
    id: roleId,
    label: t(`docs.modelRoles.${roleId}_name`),
    whatHappens: t(`docs.modelRoles.${roleId}_process`),
    whatDiffers: t(`docs.modelRoles.${roleId}_differences`),
  }
}

/** The role id a place gives its models (`place_roles`): the slot named, else
 *  the place's `default`. Null where the layer names none. */
export function placeRoleId(placeId: string, slot?: string): string | null {
  const roles = profiles.value.place_roles[placeId]
  if (!roles) return null
  return (slot ? roles[slot] : undefined) ?? roles.default ?? null
}

/** The role a place gives its models, in the reader's language, or null. */
export function placeRoleFor(placeId: string, t: Translate, slot?: string): ModelRole | null {
  return roleFor(placeRoleId(placeId, slot), t)
}

export function useModelRegister() {
  if (!asked) asked = load()

  function factsFor(modelId: string): ModelFacts | undefined {
    const bare = bareName(modelId)
    if (facts.value[bare]) return facts.value[bare]
    const alias = profiles.value.aliases[bare]
    return alias && !alias.startsWith('@') ? facts.value[alias] : undefined
  }

  /** The facts of the card, read off the models layer's variant and family. */
  function profileFacts(modelId: string): ModelFacts | undefined {
    const series = familyId(modelId)
    if (series) {
      const f = profiles.value.families[series]!
      const members = f.variants.map(k => profiles.value.variants[k]).filter((v): v is ProfileVariant => !!v)
      const years = members.map(v => v.year).filter((y): y is number => !!y)
      const steps = (Object.keys(MARK_LEVEL) as Openness[]).filter(o => members.some(v => v.openness === o))
      return {
        maker: f.maker,
        country: f.country,
        ...(years.length ? { year_from: Math.min(...years), year: Math.max(...years) } : {}),
        ...(steps.length ? { openness: steps.length === 1 ? steps[0]! : steps } : {}),
      }
    }
    const key = resolveVariantKey(modelId)
    if (!key) return undefined
    const v = profiles.value.variants[key]!
    const by = makerOf(v, profiles.value.families[v.family_id])
    return {
      name: v.name,
      maker: by.maker,
      country: by.country || undefined,
      year: v.year,
      openness: v.openness,
      params_b: v.params_b,
      params_b_estimate: v.params_b_estimate,
    }
  }

  /** What the model is called where the place has no name of its own for it:
   *  the variant's full name ('Stable Diffusion 3.5 Large') before the
   *  register's short one. */
  function nameOf(modelId: string): string {
    return profileFacts(modelId)?.name ?? factsFor(modelId)?.name ?? ''
  }

  /**
   * How big, for the place beside the name on the chip. Billions up to a
   * thousand, trillions above -- and a dash where the maker publishes no
   * figure, because an empty place reads as a small model.
   */
  function sizeLabel(modelId: string, locale: string): string {
    const f = factsFor(modelId)
    if (!f) return ''
    const n = f.params_b
    if (n === null || n === undefined) return '–'
    const fmt = new Intl.NumberFormat(locale, { maximumFractionDigits: 1 })
    return n >= 1000 ? `${fmt.format(n / 1000)}T` : `${fmt.format(n)}B`
  }

  /**
   * What is known of the size, as one text: the figure and the class
   * ('27B · small'), the class alone for a closed model ('very large'), or
   * nothing. For the line of the card at a row head, which has no `aside`.
   */
  function sizeWords(modelId: string, t: Translate, locale: string): string {
    const f = factsFor(modelId)
    if (!f) return ''
    const size = sizeClass(f)
    return [
      f.params_b === null || f.params_b === undefined ? '' : sizeLabel(modelId, locale),
      size ? t(`modelInfo.size.${size}`) : '',
    ].filter(Boolean).join(' · ')
  }

  /**
   * The same for the `aside` of a model chip, where the registry puts the size
   * (a list is read for which models are big without touching each one) -- so
   * for a model the register holds without a figure or a class, the dash of
   * `sizeLabel` stands: an empty place reads as a small model. A model the
   * register does not hold gets nothing, as before.
   */
  function sizeText(modelId: string, t: Translate, locale: string): string {
    return sizeWords(modelId, t, locale) || sizeLabel(modelId, locale)
  }

  /**
   * The card. `name` is what the model is called here; `t` turns the register's
   * step of openness into the reader's word. The register holds the step,
   * never a word, so the same entry serves every language. The size is not on
   * this card: it stands in the chip's `aside` (`sizeText`), where a list is
   * read for it. Where the model is reached through a service, the caller
   * adds the route (`ChipInfo.route`); the register knows models, not this
   * installation's keys.
   */
  function infoFor(
    modelId: string,
    name: string,
    t: Translate,
    roleId?: string | null,
  ): ChipInfo | undefined {
    // The register's entry, else what the models layer records for the
    // variant: an output config ('flux2_diffusers') or a media model the
    // register does not list has its maker, year and openness there.
    const f = factsFor(modelId) ?? profileFacts(modelId)
    if (!f) return undefined
    const parts = [
      f.maker,
      f.year ? (f.year_from && f.year_from < f.year ? `${f.year_from}–${f.year}` : String(f.year)) : '',
    ].filter(Boolean)
    const info: ChipInfo = { name }
    if (parts.length) info.line = parts.join(' · ')
    const steps = f.openness ? [f.openness].flat() : []
    if (steps.length) {
      info.mark = {
        level: steps.length === 1 ? MARK_LEVEL[steps[0]!] : 'partial',
        text: steps.map(o => t(`modelInfo.openness.${o}`)).join(' · '),
      }
    }
    // A card with nothing but the name repeats the chip.
    if (!info.line && !info.mark) return undefined
    // Where the models layer holds a profile, the card offers it
    // (components/InfoCardFacts.vue, components/ModelSteckbrief.vue).
    if (holdsProfile(modelId)) {
      info.modelKey = modelId
      if (roleId) info.roleId = roleId
    }
    return info
  }

  /**
   * The line a list of language models offers this model under
   * (`modelLabelOf`). `label` is the name the list itself gives; it stands
   * where the register holds no entry, without the service the list names in
   * brackets at its end. `local` is the word a model of this platform's own
   * machines (`isLocalModel`) carries at the end ('lokal'), '' for any other.
   */
  function modelLabel(modelId: string, label: string, locale: string, local = ''): string {
    // No id is no model: the row „Default (Settings)" keeps its brackets.
    if (!modelId) return label
    return [modelLabelOf(factsFor(modelId), label.replace(SERVICE_SUFFIX, ''), locale), local]
      .filter(Boolean).join(' ')
  }

  /**
   * The order every list of language models offers its models in
   * (2026-10-27): the models of this platform's own machines first, then the
   * provider's; within each from the smallest to the largest -- the published
   * count, else the register's estimate -- and where two are the same size,
   * alphabetically by the line the list shows. A model of no known size stands
   * at the end of its half.
   *
   * The members of one family stand together, from the weakest to the
   * strongest (since 2026-11-24): where the size does not tell them apart, the
   * family is sorted in under its name and its members follow the register's
   * order ('Gemini 4': Hydrogen, Neon, then Argon and Carbon level), not the
   * alphabet. Models that share a place stand by their line.
   */
  function ordered<T>(
    models: readonly T[],
    read: (m: T) => { local: boolean; key: string; label: string },
    locale: string,
  ): T[] {
    const collator = new Intl.Collator(locale, { numeric: true, sensitivity: 'base' })
    const bySize = (a: number | null, b: number | null) =>
      a === b ? 0 : a === null ? 1 : b === null ? -1 : a - b
    const place: Record<string, { family: string; rank: number }> = {}
    for (const [family, members] of Object.entries(families.value)) {
      members.forEach((level, rank) => {
        for (const bare of ([] as string[]).concat(level)) place[bare] = { family, rank }
      })
    }
    return models
      .map(m => {
        const r = read(m)
        const p = place[bareName(r.key)]
        return {
          m,
          local: r.local,
          size: orderSize(factsFor(r.key)),
          group: p ? p.family : r.label,
          rank: p ? p.rank : 0,
          label: r.label,
        }
      })
      .sort((a, b) =>
        Number(b.local) - Number(a.local)
        || bySize(a.size, b.size)
        || collator.compare(a.group, b.group)
        || a.rank - b.rank
        || collator.compare(a.label, b.label))
      .map(e => e.m)
  }

  /** The models a lineup stands for, as bare names. Empty while the register
   *  has not arrived, and empty for a lineup it does not name. */
  function lineup(id: string): string[] {
    return lineups.value[id] || []
  }

  return {
    factsFor, nameOf, sizeLabel, sizeWords, sizeText, infoFor, modelLabel, ordered, lineup, lineups,
    profiles, resolveVariantKey, profileFor, roleFor, placeRoleFor, placeRoleId,
    configured, configuredModel,
  }
}
