/**
 * Image analysis in SettingsView.vue stays strictly local (UCD-658):
 * - Its recommendation line states local execution (never the active cloud
 *   provider label such as "OpenRouter (EU-server-only, DSGVO)") and omits
 *   the reasoning-effort suffix.
 * - Its <datalist> offers only local vision models and zero cloudChoices.
 * - If a saved file still carries an external provider id in
 *   IMAGE_ANALYSIS_MODEL, the row shows the local-only warning instead of
 *   an external provider route badge.
 * - Every one of the 11 locales defines both keys.
 */
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { ref, reactive } from 'vue'

const { auth, requests, chatModels } = vi.hoisted(() => ({
  auth: { isAdmin: true, fetchMe: (() => {}) as () => void },
  requests: { count: 0 },
  chatModels: [
    { id: 'openrouter/google/gemini-4-neon', register: 'Gemini 4 Neon', service: 'openrouter', available: true },
    { id: 'mistral/mistral-large-4-0', register: 'Mistral Large 4', service: 'mistral', available: true },
  ],
}))

const authState = reactive(auth)
const requestState = reactive(requests)
vi.mock('@/stores/labAuth', () => ({ useLabAuthStore: () => authState }))
vi.mock('@/stores/dateRequests', () => ({ useDateRequestsStore: () => requestState }))
vi.mock('@/composables/useChatModels', () => ({ useChatModels: () => ({ models: ref(chatModels) }) }))

import i18n from '@/i18n'
import { ar } from '@/i18n/ar'
import { bg } from '@/i18n/bg'
import { de } from '@/i18n/de'
import { en } from '@/i18n/en'
import { es } from '@/i18n/es'
import { fr } from '@/i18n/fr'
import { he } from '@/i18n/he'
import { ko } from '@/i18n/ko'
import { tr } from '@/i18n/tr'
import { uk } from '@/i18n/uk'
import { zhHant } from '@/i18n/zhHant'
import SettingsView from '../SettingsView.vue'

const STUBS = [
  'SettingsAuthModal', 'SessionExportView', 'MarkdownLiteText', 'ModelMatrixTab', 'BackendStatusTab',
  'ApiManagementTab', 'KnowledgeLibraryTab', 'LoraRegisterTab', 'CapabilityStrip', 'DsgvoBadge',
  'SchedulingTab', 'MemberManagementTab',
]

let wrapper: VueWrapper | undefined

function stubApi(overrides: { imageAnalysisModel?: string } = {}) {
  const imageModel = overrides.imageAnalysisModel ?? 'local/qwen3-vl:8b'
  vi.stubGlobal('fetch', vi.fn(async (url: string) => {
    if (url.includes('/api/settings/check-auth')) {
      return { ok: true, json: async () => ({ authenticated: true }) }
    }
    if (url.includes('/api/settings/providers')) {
      return {
        ok: true,
        json: async () => ({
          providers: [
            { name: 'openrouter', label: 'OpenRouter', has_key: true, key_file: true, key_field: 'OPENROUTER_API_KEY' },
            { name: 'mistral', label: 'Mistral AI', has_key: true, key_file: true, key_field: 'MISTRAL_API_KEY' },
          ],
        }),
      }
    }
    if (url.includes('/api/settings/llm-models')) {
      return {
        ok: true,
        json: async () => ({
          success: true,
          models: [
            { id: 'local/qwen3-vl:8b', name: 'qwen3-vl:8b', size: '17.5 GB', vision: true },
            { id: 'local/qwen3.5:4b', name: 'qwen3.5:4b', size: '9.3 GB', vision: true },
            { id: 'local/qwen3:14b', name: 'qwen3:14b', size: '29.5 GB', vision: false },
          ],
        }),
      }
    }
    if (url.includes('/api/settings/gpu-info')) {
      return { ok: true, json: async () => ({ detected: true, gpu_name: 'NVIDIA GeForce RTX 5090', vram_gb: 32 }) }
    }
    if (url.includes('/api/settings/model-capabilities')) {
      return { ok: true, json: async () => ({ capabilities: [], roles: {} }) }
    }
    if (url === '/api/settings/') {
      return {
        ok: true,
        json: async () => ({
          current: {
            EXTERNAL_LLM_PROVIDER: 'openrouter',
            STAGE1_TEXT_MODEL: 'openrouter/deepseek/deepseek-v4.1-flash-1017 none',
            STAGE2_INTERCEPTION_MODEL: 'openrouter/google/gemini-4-neon',
            STAGE2_OPTIMIZATION_MODEL: 'openrouter/z-ai/glm-5.3',
            STAGE3_MODEL: 'openrouter/mistralai/mistral-large-4-0 low',
            CHAT_HELPER_MODEL: 'openrouter/google/gemini-4-neon',
            PERSONA_MODEL: 'openrouter/google/gemini-4-neon',
            RESONA_MODEL: 'openrouter/google/gemini-4-neon',
            IMAGE_ANALYSIS_MODEL: imageModel,
            CODING_MODEL: 'openrouter/google/gemini-4-neon',
            KNOWLEDGE_PROCESSING_MODEL: 'openrouter/google/gemini-4-neon',
            SAFETY_MODEL: 'shieldstral:3b',
          },
          matrix: {
            vision_preset: { IMAGE_ANALYSIS_MODEL: 'local/qwen3-vl:8b' },
            local_preset: {
              label: 'Local',
              EXTERNAL_LLM_PROVIDER: 'none',
              DSGVO_CONFORMITY: true,
              models: { STAGE2_INTERCEPTION_MODEL: 'local/qwen3.5:4b' },
            },
            llm_presets: {
              openrouter: {
                label: 'OpenRouter (EU-server-only, DSGVO)',
                EXTERNAL_LLM_PROVIDER: 'openrouter',
                DSGVO_CONFORMITY: true,
                DSGVO_NOTE: 'EU-server-only',
                models: { STAGE2_INTERCEPTION_MODEL: 'openrouter/google/gemini-4-neon' },
              },
            },
          },
          defaults_in_use: [],
          last_user_models: {},
          local_not_installed: [],
          dsgvo_review: [],
        }),
      }
    }
    return { ok: false, status: 404, json: async () => ({}) }
  }))
}

async function openSettings(locale: 'de' | 'en' = 'de', overrides: { imageAnalysisModel?: string } = {}) {
  i18n.global.locale.value = locale
  stubApi(overrides)
  wrapper = mount(SettingsView, {
    global: { plugins: [i18n], stubs: Object.fromEntries(STUBS.map((name) => [name, true])) },
  })
  await flushPromises()
  return wrapper
}

function rowForInputList(listId: string) {
  const input = wrapper!.find(`input[list="${listId}"]`)
  expect(input.exists()).toBe(true)
  return input.element.closest('tr') as HTMLElement
}

beforeEach(() => {
  authState.isAdmin = true
  authState.fetchMe = vi.fn()
  requestState.count = 0
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  vi.unstubAllGlobals()
})

describe('SettingsView: IMAGE_ANALYSIS_MODEL stays local', () => {
  it('shows a local-only recommendation under Bildanalyse in DE, never the cloud preset label', async () => {
    await openSettings('de')
    const visionRow = rowForInputList('llm-models-IMAGE_ANALYSIS_MODEL')
    const rec = visionRow.querySelector('.role-recommendation')!.textContent!.trim()
    expect(rec).toBe('Empfohlen (lokal): qwen3-vl:8b.')
    expect(rec).not.toContain('OpenRouter')
    expect(rec).not.toContain('DSGVO')
    expect(rec).not.toContain('Denkstufe')

    const langRow = rowForInputList('llm-models-STAGE2_INTERCEPTION_MODEL')
    const langRec = langRow.querySelector('.role-recommendation')!.textContent!.trim()
    expect(langRec).toContain('Empfohlen in OpenRouter (EU-server-only, DSGVO): google/gemini-4-neon.')
    expect(langRec).toContain('Denkstufe')
  })

  it('shows a local-only recommendation in EN', async () => {
    await openSettings('en')
    const visionRow = rowForInputList('llm-models-IMAGE_ANALYSIS_MODEL')
    expect(visionRow.querySelector('.role-recommendation')!.textContent!.trim())
      .toBe('Recommended (local): qwen3-vl:8b.')
  })

  it('lists only local vision models in IMAGE_ANALYSIS_MODEL datalist and excludes cloudChoices', async () => {
    await openSettings('de')
    const visionValues = wrapper!
      .findAll('datalist#llm-models-IMAGE_ANALYSIS_MODEL option')
      .map((o) => o.attributes('value'))
    expect(visionValues).toEqual(['qwen3-vl:8b', 'qwen3.5:4b'])
    expect(visionValues).not.toContain('google/gemini-4-neon')
    expect(visionValues).not.toContain('mistral-large-4-0')
    expect(visionValues).not.toContain('qwen3:14b')

    const langValues = wrapper!
      .findAll('datalist#llm-models-STAGE2_INTERCEPTION_MODEL option')
      .map((o) => o.attributes('value'))
    expect(langValues).toContain('qwen3:14b')
    expect(langValues).toContain('google/gemini-4-neon')
  })

  it('warns instead of showing a cloud route if IMAGE_ANALYSIS_MODEL holds an external id', async () => {
    await openSettings('de', { imageAnalysisModel: 'openrouter/google/gemini-4-neon' })
    const visionRow = rowForInputList('llm-models-IMAGE_ANALYSIS_MODEL')
    const note = visionRow.querySelector('.cap-note')!.textContent!.trim()
    expect(note).toContain('ausschließlich lokal')
    expect(visionRow.textContent).not.toContain('über OpenRouter')
  })

  it('defines recommendedLocal and localOnlyWarning in all 11 locales', () => {
    const all = { ar, bg, de, en, es, fr, he, ko, tr, uk, zhHant }
    for (const [code, messages] of Object.entries(all)) {
      const models = (messages as { settings: { models: Record<string, string> } }).settings.models
      expect(models.recommendedLocal, `${code}: recommendedLocal`).toContain('{model}')
      expect(models.localOnlyWarning?.trim().length, `${code}: localOnlyWarning`).toBeGreaterThan(10)
    }
  })
})
