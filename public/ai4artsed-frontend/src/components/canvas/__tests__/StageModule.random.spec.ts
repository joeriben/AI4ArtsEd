/**
 * A Canvas interception node on a random perspective (StageModule.vue): it says
 * that every run draws, shows after a run what was drawn, and becomes a fixed
 * perspective as soon as somebody writes on it. The draw itself is the
 * executor's (devserver/tests/test_context_pool.py).
 *
 * The parent writes an emitted value into the node in place, so the tests do
 * what views/canvas_workflow.vue does (handleUpdateNodeInterceptionPreset).
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { reactive, nextTick } from 'vue'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'
import StageModule from '../StageModule.vue'
import type { CanvasNode, InterceptionPreset } from '@/types/canvas'

beforeEach(() => {
  i18n.global.locale.value = 'en'
  setActivePinia(createPinia())
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) }))
})
afterEach(() => vi.unstubAllGlobals())

const NOH = { name: { en: 'Noh theatre', de: 'N\u014d-Theater' }, context: 'You take the stance of Noh theatre.' }
const after = (config_id: string) => ({
  type: 'interception', output: 'written', error: null, model: 'm', config_id, drawn: NOH,
})

function stage(fields: Partial<CanvasNode>, executionResult?: unknown) {
  const node = reactive({ id: 'n', type: 'interception', x: 0, y: 0, llmModel: 'm', ...fields }) as CanvasNode
  const wrapper = mount(StageModule, {
    props: {
      node,
      selected: false,
      executionResult,
      'onUpdate-context-prompt': (text: string) => { node.contextPrompt = text },
      'onUpdate-interception-preset': (preset: string, text: string) => {
        node.interceptionPreset = preset as InterceptionPreset
        node.contextPrompt = text
        node.configId = undefined
      },
    } as any,
    global: { plugins: [i18n] },
  })
  const line = () => (wrapper.find('.drawn-stance').exists() ? wrapper.find('.drawn-stance').text() : null)
  const field = () => (wrapper.find('.prompt-textarea').element as HTMLTextAreaElement).value
  return { node, wrapper, line, field }
}

describe('StageModule: a random perspective', () => {
  it('says that every run draws, and after a run what was drawn', async () => {
    const s = stage({ interceptionPreset: 'random_artform', contextPrompt: '' })
    expect(s.line()).toBe('Every run draws a new stance.')
    expect(s.field()).toBe('')
    await s.wrapper.setProps({ executionResult: after('random_artform') } as any)
    expect(s.line()).toBe('Noh theatre')
    expect(s.field()).toBe(NOH.context)
  })

  it('lets go of the stance when another random perspective is chosen', async () => {
    const s = stage({ interceptionPreset: 'random_artform', contextPrompt: '' }, after('random_artform'))
    s.node.interceptionPreset = 'random_instruction'
    await nextTick()
    expect(s.line()).toBe('Every run draws a new stance.')
    expect(s.field()).toBe('')
  })

  it('is fixed once somebody writes on it', async () => {
    const s = stage({ interceptionPreset: 'random_artform', contextPrompt: '' }, after('random_artform'))
    await s.wrapper.find('.prompt-textarea').setValue(NOH.context + ' Slowly.')
    expect(s.node.interceptionPreset).toBe('user_defined')
    expect(s.node.contextPrompt).toBe(NOH.context + ' Slowly.')
    expect(s.line()).toBeNull()
  })

  it('takes a text over the perspective an authored node names by id', async () => {
    const s = stage({ configId: 'random_artform' }, after('random_artform'))
    expect(s.line()).toBe('Noh theatre')
    expect(s.field()).toBe(NOH.context)
    await s.wrapper.find('.prompt-textarea').setValue('mine')
    expect(s.node.configId).toBeUndefined()
    expect(s.node.contextPrompt).toBe('mine')
    expect(s.line()).toBeNull()
  })

  it('shows no die on a given perspective', () => {
    expect(stage({ interceptionPreset: 'bauhaus', contextPrompt: 'Form follows function.' }).line()).toBeNull()
    expect(stage({ configId: 'bauhaus' }).line()).toBeNull()
  })
})
