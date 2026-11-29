/**
 * The model choice of the Text Lab's instruments: every text model of its three
 * rows off the service, keyed by folder name, as the lines of one drop-down.
 *
 * Lifted out of views/latent_lab/representation_engineering.vue when the live
 * text surface (views/live_text.vue) needed the same choice; two copies of it
 * would be the parallel structure Rule 13 forbids
 * (docs/ELEMENT_STRUCTURE_REGISTRY.md, `useTextModelChoice`). What a surface
 * does with the chosen model stays the surface's.
 *
 * The list starts on the table's `representation_engineering_default`, the
 * model the repetition guard and the strength scale were set on; where that one
 * is not installed, on the first.
 */
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { apiBase } from '@/services/labApi'

export interface TextPresetInfo {
  id: string
  vram_gb: number
  params_b?: number
  description: string
  suggested_quant?: string | null
  rows?: string[]
}

export function useTextModelChoice() {
  const { t } = useI18n()

  const presets = ref<Record<string, TextPresetInfo>>({})
  // A folder name from the service's list; empty until the list has come.
  const selectedPreset = ref('')

  const activeModelId = computed(() => {
    const preset = selectedPreset.value ? presets.value[selectedPreset.value] : undefined
    return preset ? preset.id : ''
  })

  // Why the list did not come; empty while it stands or is on its way.
  const presetsError = ref('')

  async function fetchPresets() {
    try {
      const resp = await fetch(`${apiBase()}/api/text/presets?scenario=all`)
      if (!resp.ok) {
        // A refusal of the route arrives here as a status, with its cause in
        // the body's `error`: 400 for an unknown row, 503 while ComfyUI's card
        // cannot be read, 500 while the table cannot be read.
        let reason = `HTTP ${resp.status}`
        try {
          const body = await resp.json()
          if (body && typeof body.error === 'string' && body.error) reason = body.error
        } catch { /* no JSON body: the status is all there is */ }
        presetsError.value = reason
        return
      }
      const data = await resp.json()
      presets.value = data.presets || {}
      presetsError.value = ''
      const keys = Object.keys(presets.value)
      if (keys.length && !presets.value[selectedPreset.value]) {
        const start = data.default_key as string | null | undefined
        selectedPreset.value = start && presets.value[start] ? start : keys[0]!
      }
    } catch (e) {
      // Only a network failure or an answer that is no JSON lands here.
      presetsError.value = e instanceof Error ? e.message : String(e)
    }
  }

  /**
   * The models as the lines of the drop-down, smallest first.
   *
   * The name on a line is the tail of the id the service reports, never a
   * literal in the code: the platform forbids model identifiers in code, and a
   * hand-written name is one deployment away from naming something that is no
   * longer there. After the name stands what it leaves out - the size of the
   * card the model wants, or that it is too large for this card. The service
   * orders the list already; the sort keeps the view independent of the order
   * of the JSON keys.
   */
  const modelChoices = computed(() =>
    Object.entries(presets.value)
      .sort((a, b) =>
        (a[1].params_b ?? 0) - (b[1].params_b ?? 0) || (a[1].vram_gb ?? 0) - (b[1].vram_gb ?? 0))
      .map(([key, info]) => ({
        value: key,
        label: `${info.id.split('/').pop() ?? info.id} · ${
          info.suggested_quant === 'bf16'
            ? `${info.vram_gb} GB`
            : t('latentLab.textLab.modelPanel.wontFit')
        }`,
        title: info.description,
      }))
  )

  return { presets, selectedPreset, activeModelId, presetsError, modelChoices, fetchPresets }
}
