/**
 * A role field takes and shows a model by the path its provider publishes
 * (2026-12-23): 'anthropic/claude-opus-5.5' copied from OpenRouter's page
 * stands in the field letter for letter, before and after the save, goes
 * through OpenRouter, and is offered in the list of what the key reaches.
 */
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { reactive } from 'vue'

const { auth, requests } = vi.hoisted(() => ({
  auth: { isAdmin: true, fetchMe: (() => {}) as () => void },
  requests: { count: 0 },
}))
vi.mock('@/stores/labAuth', () => ({ useLabAuthStore: () => reactive(auth) }))
vi.mock('@/stores/dateRequests', () => ({ useDateRequestsStore: () => reactive(requests) }))

import i18n from '@/i18n'
import SettingsView from '../SettingsView.vue'

const STUBS = [
  'SettingsAuthModal', 'SessionExportView', 'MarkdownLiteText', 'ModelMatrixTab', 'BackendStatusTab',
  'ApiManagementTab', 'KnowledgeLibraryTab', 'LoraRegisterTab', 'CapabilityStrip',
  'SchedulingTab', 'MemberManagementTab', 'FeedbackTab',
]
const LISTS: Record<string, unknown> = {
  openrouter: [{ id: 'anthropic/claude-opus-5.5', text: true }, { id: 'z-ai/glm-5.3', text: true },
    { id: 'openai/gpt-5.6-terra', text: true }],
  mammouth: [{ id: 'glm-5.3', text: true }, { id: 'mistral-large-2512', text: true }],
  mistral: [{ id: 'mistral-large-2512', text: true }, { id: 'mistral-embed', text: false }],
}
const ROLE = 'STAGE2_INTERCEPTION_MODEL'

let wrapper: VueWrapper | undefined
let lists: Record<string, unknown>
let saved: Record<string, unknown> | null
/** What the lists wait for before they arrive. */
let held: Promise<void> | undefined

function answer(data: unknown, ok = true, status = 200) {
  return { ok, status, json: async () => data }
}

async function open(model: string) {
  const provider = (name: string, label: string, has_key = true) =>
    ({ name, label, has_key, key_file: true, key_field: `${name}_KEY` })
  const conform = { DSGVO_CONFORMITY: true, DSGVO_NOTE: 'EU', models: {} }
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
    const list = url.match(/provider-models\/(.+)$/)?.[1]
    if (list) await held
    if (list) return lists[list] ? answer({ models: lists[list] }) : answer({ error: 'catalogue answered HTTP 401' }, false, 502)
    if (url.includes('check-auth')) return answer({ authenticated: true })
    if (url.includes('/providers')) {
      return answer({ providers: [provider('openrouter', 'OpenRouter'), provider('anthropic', 'Anthropic', false),
        provider('mistral', 'Mistral AI'), provider('mammouth', 'Mammouth AI')] })
    }
    if (url.includes('llm-models')) return answer({ success: true, models: [{ id: 'local/qwen3:14b', name: 'qwen3:14b', size: '29.5 GB' }] })
    if (url.includes('model-capabilities')) return answer({ capabilities: [], roles: {} })
    if (url.includes('reload-settings')) return answer({ dsgvo_review: [] })
    if (url === '/api/settings/' && init?.method === 'POST') {
      saved = JSON.parse(String(init.body))
      return answer({ success: true, resolved: {} })
    }
    if (url === '/api/settings/') {
      return answer({
        current: { EXTERNAL_LLM_PROVIDER: 'openrouter', [ROLE]: model },
        matrix: { llm_presets: { openrouter: conform, mistral: conform, mammouth: { models: {} }, anthropic: { models: {} } } },
      })
    }
    return answer({}, false, 404)
  }))
  i18n.global.locale.value = 'en'
  wrapper = mount(SettingsView, { global: { plugins: [i18n], stubs: Object.fromEntries(STUBS.map(n => [n, true])) } })
  await flushPromises()
}

const field = () => wrapper!.find<HTMLInputElement>(`input[data-role-field="${ROLE}"]`)
const under = () => field().element.closest('td')!.textContent!
async function save() {
  await wrapper!.find('.save-btn').trigger('click')
  await flushPromises()
}
/** An entry taken from the list, as components/ModelNameList.vue reports it. */
async function pick(provider: string, path: string) {
  const option = wrapper!.find(`#llm-models option[data-provider="${provider}"][value="${path}"]`).element
  field().element.value = path
  field().element.dispatchEvent(new CustomEvent('input', { bubbles: true, detail: { option } }))
  await flushPromises()
}

beforeEach(() => {
  lists = { ...LISTS }
  saved = null
  held = undefined
})
afterEach(() => {
  wrapper?.unmount()
  vi.unstubAllGlobals()
})

describe('SettingsView: a model stands as its provider publishes it', () => {
  it('keeps a pasted path whole, names the provider at once, and stores it there', async () => {
    await open('')
    await field().setValue('anthropic/claude-opus-5.5 xhigh')
    expect(under()).toContain('OpenRouter')
    expect(under()).not.toContain('Anthropic')
    await save()
    expect(saved![ROLE]).toBe('openrouter/anthropic/claude-opus-5.5 xhigh')
    expect(saved!.ROUTED_FIELDS).toEqual([ROLE])
    expect(field().element.value).toBe('anthropic/claude-opus-5.5 xhigh')
  })

  it('offers what every key reaches, provider by provider, and no model without text', async () => {
    await open('')
    const groups = wrapper!.findAll('#llm-models optgroup').map(g =>
      [g.attributes('label'), g.findAll('option').map(o => o.attributes('value'))])
    expect(groups).toEqual([
      ['OpenRouter', ['anthropic/claude-opus-5.5', 'openai/gpt-5.6-terra', 'z-ai/glm-5.3']],
      ['Mistral AI', ['mistral-large-2512']],
      ['Mammouth AI', ['glm-5.3', 'mistral-large-2512']],
      ['Local', ['qwen3:14b']],
    ])
  })

  it('stores an entry with the provider it was taken from, also with a level written after it', async () => {
    await open('')
    await pick('mammouth', 'mistral-large-2512')
    await field().setValue('mistral-large-2512 l')
    await field().setValue('mistral-large-2512 low')
    await save()
    expect(saved![ROLE]).toBe('mammouth/mistral-large-2512 low')
  })

  it('shows a stored value whole where its first part is no provider with a key', async () => {
    await open('anthropic/claude-opus-5.6 xhigh')
    expect(field().element.value).toBe('anthropic/claude-opus-5.6 xhigh')
    expect(under()).toContain('No API key for Anthropic.')
  })

  it('says of a stored path that its provider does not list it', async () => {
    await open('openrouter/opus-5.6')
    expect(field().element.value).toBe('opus-5.6')
    expect(under()).toContain("Missing from OpenRouter's model list")
  })

  it('says of a typed path nobody lists so, once the field is left', async () => {
    await open('')
    await field().trigger('focus')
    await field().setValue('anthropic/claude-opus-5.6')
    expect(under()).not.toContain('No provider')
    await field().trigger('blur')
    expect(under()).toContain('No provider of this installation carries this path.')
    await save()
    expect(saved!.ROUTED_FIELDS).toEqual([])
  })

  it('names the cause where a list did not arrive, and leaves the field with its provider', async () => {
    delete lists.openrouter
    await open('openrouter/z-ai/glm-5.3')
    expect(wrapper!.text()).toContain('Model list of OpenRouter unavailable: catalogue answered HTTP 401')
    await field().setValue('z-ai/glm-5.3 low')
    await save()
    expect(saved![ROLE]).toBe('openrouter/z-ai/glm-5.3 low')
  })

  it('leaves the provider alone when only the level changes, whoever else lists the path', async () => {
    for (const withList of [true, false]) {
      if (!withList) delete lists.mammouth
      await open('mammouth/mistral-large-2512')
      await field().setValue('mistral-large-2512 low')
      expect(under()).toContain('Mammouth AI')
      await save()
      expect(saved![ROLE]).toBe('mammouth/mistral-large-2512 low')
      wrapper!.unmount()
    }
  })

  it('does not put another model under a provider whose list did not arrive', async () => {
    delete lists.openrouter
    await open('openrouter/z-ai/glm-5.3')
    await field().setValue('mistral/mistral-large-2512')
    await save()
    expect(saved![ROLE]).toBe('mistral/mistral-large-2512')
    await field().setValue('local/qwen3:8b')
    await save()
    expect([saved![ROLE], saved!.ROUTED_FIELDS]).toEqual(['local/qwen3:8b', []])
  })

  it('waits with a save for lists still on their way', async () => {
    let arrive = () => {}
    held = new Promise<void>(resolve => { arrive = resolve })
    await open('')
    await field().setValue('mistral-large-2512')
    await save()
    expect(saved).toBeNull()
    arrive()
    await flushPromises()
    expect([saved![ROLE], saved!.ROUTED_FIELDS]).toEqual(['mistral/mistral-large-2512', [ROLE]])
  })

  it('says of a name without a slash that nobody carries it', async () => {
    await open('nobody-3')
    expect(under()).toContain('No provider of this installation carries this path.')
    await field().setValue('qwen3:14b')
    expect(under()).not.toContain('No provider')
  })
})
