/**
 * The model chip of the create box: a press on the model's name opens the
 * values it can be set to, and a run sends those that are not the model's own.
 * No model and no server: the cards, the streams and `fetch` are stand-ins.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'
import X2X from '../x2x_flow.vue'

const card = (choices: object | null) => ({
  name: { en: 'Model' }, quality_rating: null, estimated_duration_seconds: null, gpu_vram_mb: null, choices,
})
const PICTURE = card({
  ratio: { steps: ['16:9', '1:1', '9:16'], default: '1:1' },
  size: { steps: ['1k', '1.5k', '2k'], default: '1k' },
})
vi.mock('@/services/api', async (original) => ({
  ...(await original<object>()),
  getOutputCards: async (ids: string[]) =>
    Object.fromEntries(ids.map((id) => [id, id.startsWith('trellis') || id.includes('code') ? card(null) : PICTURE])),
}))

class NoWatcher { observe() {} unobserve() {} disconnect() {} }
const browser = globalThis as any
browser.ResizeObserver ??= NoWatcher
browser.IntersectionObserver ??= NoWatcher
browser.matchMedia ??= () => ({ matches: false, addEventListener() {}, removeEventListener() {} })
browser.scrollTo ??= () => {}

const opened: URL[] = []
class StandInEventSource {
  static CLOSED = 2
  onerror: (() => void) | null = null
  constructor(url: string) { opened.push(new URL(url, 'http://localhost')) }
  addEventListener() {}
  close() {}
}

let w: VueWrapper<any>
let vm: any
beforeEach(async () => {
  setActivePinia(createPinia())
  opened.length = 0
  vi.stubGlobal('fetch', vi.fn(async () => ({
    ok: true, status: 200, headers: { get: () => 'application/json' }, json: async () => ({}), text: async () => '{}',
  })))
  vi.stubGlobal('EventSource', StandInEventSource)
  w = mount(X2X, { global: { plugins: [i18n] } })
  vm = w.vm
  vm.onMediumClick('image')
  await flushPromises()
})
afterEach(() => {
  w.unmount()
  vi.unstubAllGlobals()
})

/** A run of the model the box names, as the press sends it. */
async function sent(over: { cfg?: string; provides?: boolean } = {}): Promise<URLSearchParams> {
  const origin = vm.originNow()
  void vm.finishRun('a house', over.cfg ?? vm.runConfigId, {}, 'a house', 'a house', null, vm.beginRun(), origin, '', over.provides)
  await vi.waitFor(() => expect(opened.length).toBeGreaterThan(0))
  return opened.splice(0).pop()!.searchParams
}
/** The arrow after a value, by the place of its line. */
const forward = (line: number) => w.findAll('.param')[line]!.findAll('.turn')[1]!.trigger('click')

describe('the model chip', () => {
  it('opens the values of the model, not the choice of models', async () => {
    expect(w.find('.param').exists()).toBe(false)
    await w.find('.cr-chip').trigger('click')
    expect(w.findAll('.param .on').map((v) => v.text())).toEqual(['1:1', '1k'])
    expect(w.find('[role="listbox"]').exists()).toBe(false)
    await w.find('.cr-chip').trigger('click')
    expect(w.find('.param').exists()).toBe(false)
  })

  it('is a plain name where the model has nothing to set', async () => {
    vm.onMediumClick('code')
    await flushPromises()
    expect(w.find('.cr-chip').exists()).toBe(false)
    expect(w.find('.cr-model .cr-name').text()).not.toBe('')
  })

  it('sends nothing until a value is changed, and then the changed one alone', async () => {
    const plain = await sent()
    expect(['aspect_ratio', 'size', 'seconds'].map((k) => plain.get(k))).toEqual([null, null, null])
    await w.find('.cr-chip').trigger('click')
    await forward(0)
    const wide = await sent()
    expect(wide.get('aspect_ratio')).toBe('9:16')
    expect(wide.get('size')).toBeNull()
  })

  it('sends nothing for a value tried and put back', async () => {
    await w.find('.cr-chip').trigger('click')
    await forward(0)
    await w.findAll('.param')[0]!.findAll('.turn')[0]!.trigger('click')
    expect(vm.chosen.image).toEqual({})
  })

  it('closes the values on a press elsewhere and on Escape, and then stays closed', async () => {
    await w.find('.cr-chip').trigger('click')
    document.body.dispatchEvent(new Event('pointerdown', { bubbles: true }))
    await flushPromises()
    expect(vm.paramsOpen).toBe(false)
    await w.find('.cr-chip').trigger('click')
    document.body.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
    await flushPromises()
    expect(vm.paramsOpen).toBe(false)
  })

  it('does not open them again by itself when the model has values again', async () => {
    await w.find('.cr-chip').trigger('click')
    vm.onMediumClick('code')
    await flushPromises()
    vm.onMediumClick('image')
    await flushPromises()
    expect(w.find('.cr-chip').exists()).toBe(true)
    expect(vm.paramsOpen).toBe(false)
  })

  it('keeps the seed when a value changes, and draws a new one when nothing did', async () => {
    const first = (await sent()).get('seed')
    await w.find('.cr-chip').trigger('click')
    await forward(1)
    const larger = await sent()
    expect(larger.get('size')).toBe('1.5k')
    expect(larger.get('seed')).toBe(first)
    expect((await sent()).get('seed')).not.toBe(first)
  })

  it('leaves a picture another run needs, and a run of another model, as they are', async () => {
    await w.find('.cr-chip').trigger('click')
    await forward(0)
    expect((await sent({ provides: true })).get('aspect_ratio')).toBeNull()
    expect((await sent({ cfg: 'some_other_model' })).get('aspect_ratio')).toBeNull()
  })
})
