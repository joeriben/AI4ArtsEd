/**
 * The Latent Lab's top bar names the model at work (UCD-760, 2026-12-11).
 *
 * From 2026-12-04 (e63a24917) to 2026-12-11 the running model stood in a chip
 * at the bottom right of the favourites strip and of the start page, and the
 * bar's right group stood empty. The chip is gone again and the model is back
 * in `.shell-bar-right`: its name and place, the canonical `.wait-ring` before
 * them, and the trigger for the model's profile beside them. With nothing at
 * work the group stays empty and still holds its side of the bar.
 *
 * Nothing here reaches the network: every child component is stubbed, and the
 * router is a stand-in that knows one address.
 */
import { describe, it, expect, vi, afterEach } from 'vitest'
import { shallowMount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'
import { beginRunStream, endRunStream, noteRunPlace, type RunOwner } from '@/composables/useRunPlace'

vi.mock('vue-router', () => ({
  useRoute: () => ({ params: { instrument: 'overview' }, query: {}, path: '/latent-lab/overview' }),
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}))

class NoWatcher { observe() {} unobserve() {} disconnect() {} }
const browser = globalThis as any
browser.ResizeObserver ??= NoWatcher
browser.IntersectionObserver ??= NoWatcher
browser.matchMedia ??= () => ({ matches: false, media: '', addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} })

import LatentLab from '../latent_lab.vue'

let owner: RunOwner | null = null

function mountLab() {
  setActivePinia(createPinia())
  return shallowMount(LatentLab, {
    global: { plugins: [i18n], stubs: { ModelInfoTrigger: { name: 'ModelInfoTrigger', props: ['modelKey'], template: '<span class="mit-stub" :data-key="modelKey"></span>' } } },
  })
}

describe('latent_lab.vue — the model at work stands in the top bar', () => {
  afterEach(() => {
    if (owner) endRunStream(owner)
    owner = null
  })

  it('keeps the right group empty while nothing runs', async () => {
    const w = mountLab()
    await flushPromises()
    const right = w.find('.shell-bar > .shell-bar-right')
    expect(right.exists()).toBe(true)
    expect(right.find('.bar-place').exists()).toBe(false)
    expect(right.find('.mit-stub').exists()).toBe(false)
    w.unmount()
  })

  it('names the model, its place, the waiting ring and the profile trigger during a run', async () => {
    owner = {}
    beginRunStream(owner, 'connecting')
    noteRunPlace({ model: 'mistral/mistral-large-4', local: false }, owner)
    const w = mountLab()
    await flushPromises()
    const place = w.find('.shell-bar > .shell-bar-right > .bar-place')
    expect(place.exists()).toBe(true)
    // The ring leads the line.
    expect(place.element.firstElementChild?.classList.contains('wait-ring')).toBe(true)
    expect(place.find('.bar-place-model').text()).not.toBe('')
    expect(place.attributes('title')).toContain('mistral-large-4')
    const trigger = w.find('.shell-bar > .shell-bar-right > .mit-stub')
    expect(trigger.exists()).toBe(true)
    expect(trigger.attributes('data-key')).toBe('mistral/mistral-large-4')

    endRunStream(owner)
    owner = null
    await flushPromises()
    expect(w.find('.shell-bar-right .bar-place').exists()).toBe(false)
    w.unmount()
  })
})
