/**
 * The cells of the model matrix (components/ModelMatrixTab.vue): what is typed
 * stands letter for letter, each column offers its provider's live list, and a
 * path that list does not hold is named.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import i18n from '@/i18n'
import ModelMatrixTab from '@/components/ModelMatrixTab.vue'
import { useProviderCatalogues } from '@/composables/useProviderCatalogues'

const ROLE = 'STAGE2_INTERCEPTION_MODEL'
const matrix = {
  vision_preset: { IMAGE_ANALYSIS_MODEL: 'local/qwen3-vl:8b' },
  local_preset: { label: 'Local', EXTERNAL_LLM_PROVIDER: 'none', DSGVO_CONFORMITY: true, models: {} },
  llm_presets: {
    openrouter: {
      label: 'OpenRouter', EXTERNAL_LLM_PROVIDER: 'openrouter', DSGVO_CONFORMITY: null,
      models: { [ROLE]: 'openrouter/opus-5.6', STAGE3_MODEL: 'openrouter/anthropic/claude-opus-5.5 low' },
    },
  },
}
let sent: { llm_presets: { openrouter: { models: Record<string, string> } } } | null
let tab: VueWrapper

beforeEach(async () => {
  sent = null
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
    if (init?.method === 'POST') sent = JSON.parse(String(init.body))
    return { ok: true, json: async () => ({ success: true, models: [{ id: 'anthropic/claude-opus-5.5', text: true }] }) }
  }))
  i18n.global.locale.value = 'en'
  await useProviderCatalogues().load(['openrouter'])
  tab = mount(ModelMatrixTab, {
    props: { matrix, currentSettings: {}, selectedProvider: 'openrouter', localModels: [{ name: 'qwen3:14b' }] },
    global: { plugins: [i18n] },
  })
})
afterEach(() => {
  tab.unmount()
  vi.unstubAllGlobals()
})

describe('ModelMatrixTab', () => {
  it('shows the path without the column, and names one the list does not hold', () => {
    const cells = tab.findAll('td').filter(c => c.text().includes('opus'))
    expect(cells.map(c => c.find('.model-name').text())).toEqual(['opus-5.6', 'anthropic/claude-opus-5.5 low'])
    expect(cells.map(c => c.find('.cell-not-listed').exists())).toEqual([true, false])
  })

  it('keeps every letter of a typed path, the slash after the maker included', async () => {
    await tab.find('.edit-matrix-btn').trigger('click')
    const cell = tab.findAll<HTMLInputElement>('input[list="matrix-models-openrouter"]')
      .find(i => i.element.value === 'opus-5.6')!
    for (const text of ['anthropic', 'anthropic/', 'anthropic/claude-opus-5.5']) {
      await cell.setValue(text)
      expect(cell.element.value).toBe(text)
    }
    expect(tab.findAll('#matrix-models-openrouter option').map(o => o.attributes('value'))).toEqual(['anthropic/claude-opus-5.5'])
    await tab.find('.save-btn').trigger('click')
    await flushPromises()
    expect(sent!.llm_presets.openrouter.models[ROLE]).toBe('anthropic/claude-opus-5.5')
  })
})
