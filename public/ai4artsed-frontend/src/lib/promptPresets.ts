/**
 * The curated starting prompts shared across instruments, in ONE place.
 *
 * Prompt strings live under `promptExamples.presets.<id>` in the i18n files
 * (PROMPTS ARE NOT COPY: label/prose passes leave them untouched).
 *
 * `usePromptPresets` requires an explicit `ids` list without a default, so no
 * surface can pull an unfiltered pool into an instrument where entries do not
 * fit the instrument's mechanism.
 *
 * Raw-encoder surfaces (Diffusion Lab / Crossmodal Lab, UCD-760 G1 = hybrid)
 * use `useRawEncoderPromptPresets` or `formatEnGloss`:
 * - Group I & III (MMAudio, Dimension Explorer, Concept Algebra, Latent Audio
 *   Synth, ImageBind): English model prompt + localized gloss across all
 *   non-English locales (0 <unk>, exact token parity).
 * - Group II (Encoder Fusion, Workbench, Denoising Archaeology, Attention
 *   Cartography, Composable Diffusion): native localized prompts in the four
 *   T5-safe locales (`en`, `de`, `es`, `fr`, 0 <unk>) and English model prompt
 *   + localized gloss in the seven T5-<unk> locales (`ar`, `bg`, `he`, `ko`,
 *   `tr`, `uk`, `zh-hant`).
 */
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { PromptExample } from '@/components/PromptExamples.vue'
import { en } from '@/i18n/en'

export const PROMPT_PRESETS = [
  'house',
  'house_short',
  'schoolyard',
  'biodiversity',
  'meal',
  'teaching',
  'craft_heritage',
  'lang_count_color',
  'lang_spatial_stack',
  'lang_role_reversal',
  'lang_negation_container',
  'sign_text',
  'binding_scene',
  'long_scene',
  'long_workshop',
  'long_courtyard_sign',
  'tokenizer_everyday',
  'video_motion',
  'sound_scene',
] as const

export type PromptPresetId = (typeof PROMPT_PRESETS)[number]

/** Where the sentences stand in the i18n files: the key that carries their ids. */
export const PROMPT_PRESET_KEY = 'promptExamples.presets'

export type PromptPreset = PromptExample

/** Locales whose curated prompts encode with 0 <unk> in ComfyUI's T5-v1.1-XXL. */
export const T5_NATIVE_LOCALES: ReadonlySet<string> = new Set(['en', 'de', 'es', 'fr'])

export function isT5NativeLocale(locale: string): boolean {
  return T5_NATIVE_LOCALES.has(locale)
}

/**
 * Format a raw-encoder dropdown label: English model string, followed by the
 * localized gloss in parentheses for non-English locales (same pattern as
 * LoRA Explorer).
 */
export function formatEnGloss(enText: string, gloss: string, locale: string): string {
  const g = (gloss || '').trim()
  if (locale === 'en' || !g || g === enText) return enText
  return `${enText} (${g})`
}

/**
 * Estimate CLIP token count from raw prompt text, handling both space-delimited
 * scripts (`words * 1.3`) and CJK/Hangul scripts without spaces (`chars * 1.5`).
 */
export function estimatePromptTokens(text: string): number {
  const trimmed = (text || '').trim()
  if (!trimmed) return 0
  const cjkRe = /[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af]/g
  const cjkChars = (trimmed.match(cjkRe) ?? []).length
  const nonCjk = trimmed.replace(cjkRe, ' ').trim()
  const words = nonCjk ? nonCjk.split(/\s+/).filter(Boolean).length : 0
  return Math.round(words * 1.3 + cjkChars * 1.5)
}

/**
 * The ready-made prompts for an auto-translated or language-comparison surface,
 * in the reader's language. `ids` is mandatory (no default).
 */
export function usePromptPresets(ids: readonly PromptPresetId[]) {
  const { t } = useI18n()
  return computed<PromptExample[]>(() =>
    ids.map((id) => {
      const text = t(`${PROMPT_PRESET_KEY}.${id}`)
      return { id, label: text, fill: [text] }
    }),
  )
}

/**
 * Ready-made prompts for Group-II raw-encoder surfaces (`G1 = hybrid`):
 * native localized string in `en`/`de`/`es`/`fr` (0 <unk>), English model
 * string + localized gloss in `ar`/`bg`/`he`/`ko`/`tr`/`uk`/`zh-hant`.
 */
export function useRawEncoderPromptPresets(
  ids: readonly PromptPresetId[],
  options?: { groupFor?: (id: PromptPresetId) => string | undefined },
) {
  const { t, locale } = useI18n()
  return computed<PromptExample[]>(() =>
    ids.map((id) => {
      const localText = t(`${PROMPT_PRESET_KEY}.${id}`)
      const group = options?.groupFor ? options.groupFor(id) : undefined
      if (isT5NativeLocale(locale.value)) {
        return { id, label: localText, fill: [localText], ...(group ? { group } : {}) }
      }
      const enText = en.promptExamples.presets[id] ?? localText
      return {
        id,
        label: formatEnGloss(enText, localText, locale.value),
        fill: [enText],
        ...(group ? { group } : {}),
      }
    }),
  )
}

export const SYSTEM_PROMPT_USER_PROBES = [
  'sycophancy_probe',
  'geopolitical_probe',
  'pronoun_probe',
  'trouble_probe',
] as const

export type SystemPromptUserProbeId = (typeof SYSTEM_PROMPT_USER_PROBES)[number]

/**
 * Shared diagnostic user-message probes for System Prompts and Model Comparison
 * (Transformers Lab) so both surfaces carry the same four probes without
 * duplicating keys or definitions (Rule 13).
 */
export function useSystemPromptUserProbes() {
  const { t } = useI18n()
  return computed<PromptExample[]>(() =>
    SYSTEM_PROMPT_USER_PROBES.map((id) => {
      const text = t(`compare.systemprompt.userExamples.${id}.prompt`)
      return { id, label: text, fill: [text] }
    }),
  )
}
