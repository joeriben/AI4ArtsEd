/**
 * Encoder Fusion: the line under a short text and the switch „Prompt für T5
 * erweitern" (UCD-760, 2026-12-11).
 *
 * Under ~75 estimated tokens (1.3 a word) the amber line names the perspective
 * that makes a text out of a sentence; from 75 on it is gone. The switch is off
 * by default and kept for the session; the run sends it as `expand_prompt`, the
 * trigger names the expansion while such a run goes, and what T5 read comes
 * back as `t5_expansion` and stands under the switch until the field changes.
 *
 * Nothing here reaches the network: every child component is stubbed, the
 * direct run and axios are stand-ins.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { shallowMount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'

const postDirectRun = vi.fn()
vi.mock('@/services/directRun', () => ({
  postDirectRun: (...args: unknown[]) => postDirectRun(...args),
}))

vi.mock('axios', () => {
  const answer = (url: string) =>
    Promise.resolve({ data: url.includes('/entities') ? { entities: [] } : {} })
  const client: Record<string, unknown> = {
    get: vi.fn((url: string) => answer(url)),
    post: vi.fn((url: string) => answer(url)),
    isAxiosError: () => false,
    interceptors: { request: { use: vi.fn() }, response: { use: vi.fn() } },
    defaults: { headers: { common: {} } },
  }
  client.create = () => client
  return { default: client, ...client }
})

class NoWatcher { observe() {} unobserve() {} disconnect() {} }
const browser = globalThis as any
browser.ResizeObserver ??= NoWatcher
browser.IntersectionObserver ??= NoWatcher
browser.matchMedia ??= () => ({ matches: false, media: '', addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} })

import Surrealizer from '../surrealizer.vue'
import MediaInputBox from '@/components/MediaInputBox.vue'
import ShellRun from '@/components/ShellRun.vue'
import { INTERCEPTION_PRESETS } from '@/types/canvas'

const t = i18n.global.t

function words(n: number): string {
  return Array.from({ length: n }, (_, i) => `word${i}`).join(' ')
}

function mountIt(): VueWrapper {
  setActivePinia(createPinia())
  return shallowMount(Surrealizer, { global: { plugins: [i18n] } })
}

async function type(w: VueWrapper, text: string) {
  w.findComponent(MediaInputBox).vm.$emit('update:value', text)
  await flushPromises()
}

describe('surrealizer.vue — the short-text line and the T5 expansion', () => {
  let w: VueWrapper | null = null

  beforeEach(() => {
    sessionStorage.clear()
    postDirectRun.mockReset()
  })
  afterEach(() => {
    w?.unmount()
    w = null
  })

  it('shows the line under 75 estimated tokens and drops it from 75 on', async () => {
    w = mountIt()
    await flushPromises()
    expect(w.find('.ef-warn').exists()).toBe(false)

    // 57 words: round(57 * 1.3) = 74
    await type(w, words(57))
    const line = w.find('.ef-warn')
    expect(line.exists()).toBe(true)
    const story = t(INTERCEPTION_PRESETS.tellastory.labelKey)
    expect(line.text()).toBe(t('surrealizer.shortPrompt', { preset: story }))
    expect(line.text()).toContain(story)

    // 58 words: round(58 * 1.3) = 75
    await type(w, words(58))
    expect(w.find('.ef-warn').exists()).toBe(false)
  })

  it('keeps the switch off by default, labels it, and keeps it for the session', async () => {
    w = mountIt()
    await flushPromises()
    const box = w.find('.ef-expand input[type="checkbox"]')
    expect(box.exists()).toBe(true)
    expect((box.element as HTMLInputElement).checked).toBe(false)
    expect(w.find('.ef-expand').text()).toBe(t('surrealizer.expandLabel'))

    await type(w, 'a house')
    expect(w.find('.lab-hint').exists()).toBe(false)
    await box.setValue(true)
    await flushPromises()
    expect(sessionStorage.getItem('lat_lab_ef_expand')).toBe('true')
    const hint = w.find('.lab-hint')
    expect(hint.exists()).toBe(true)
    expect(hint.text()).toBe(t('surrealizer.expandHint', { count: 3 }))
    w.unmount()

    // a second mount in the same session finds it on
    w = mountIt()
    await flushPromises()
    expect((w.find('.ef-expand input').element as HTMLInputElement).checked).toBe(true)
  })

  it('sends expand_prompt, names the expansion while it runs, and shows what T5 read', async () => {
    let answer: (value: unknown) => void = () => {}
    postDirectRun.mockImplementation(() => new Promise(resolve => { answer = resolve }))
    w = mountIt()
    await flushPromises()
    await type(w, 'a house')
    await w.find('.ef-expand input').setValue(true)
    await flushPromises()

    w.findComponent(ShellRun).vm.$emit('run')
    await flushPromises()
    expect(postDirectRun).toHaveBeenCalledTimes(1)
    const body = postDirectRun.mock.calls[0]![0] as Record<string, unknown>
    expect(body.expand_prompt).toBe(true)
    expect(body.prompt).toBe('a house')
    expect(body.output_config).toBe('surrealization')
    expect(w.findComponent(ShellRun).props('title')).toBe(t('surrealizer.expandActive'))

    const read = 'a house Morning light lies on the fields.'
    answer({ status: 200, data: { status: 'success', run_id: 'run-1', t5_expansion: read, media_output: { seed: 7 } } })
    await flushPromises()
    expect(w.findComponent(ShellRun).props('title')).toBe(t('surrealizer.executeButton'))
    const shown = w.find('.ef-expansion')
    expect(shown.exists()).toBe(true)
    expect(shown.text()).toContain(t('surrealizer.expandResultLabel'))
    expect(shown.find('.ef-expansion-text').text()).toBe(read)

    // the text no longer belongs to the field once the field changes
    await type(w, 'a house by a river')
    expect(w.find('.ef-expansion').exists()).toBe(false)
  })

  it('sends expand_prompt false with the switch off and keeps the trigger title', async () => {
    let answer: (value: unknown) => void = () => {}
    postDirectRun.mockImplementation(() => new Promise(resolve => { answer = resolve }))
    w = mountIt()
    await flushPromises()
    await type(w, 'a house')
    w.findComponent(ShellRun).vm.$emit('run')
    await flushPromises()
    const body = postDirectRun.mock.calls[0]![0] as Record<string, unknown>
    expect(body.expand_prompt).toBe(false)
    expect(w.findComponent(ShellRun).props('title')).toBe(t('surrealizer.executingButton'))
    answer({ status: 200, data: { status: 'success', run_id: 'run-2', media_output: { seed: 7 } } })
    await flushPromises()
    expect(w.find('.ef-expansion').exists()).toBe(false)
  })

  it('takes the shown expansion away when the switch goes off', async () => {
    postDirectRun.mockResolvedValue({ status: 200, data: { status: 'success', run_id: 'run-3', t5_expansion: 'a house and more', media_output: { seed: 7 } } })
    w = mountIt()
    await flushPromises()
    await type(w, 'a house')
    await w.find('.ef-expand input').setValue(true)
    w.findComponent(ShellRun).vm.$emit('run')
    await flushPromises()
    expect(w.find('.ef-expansion').exists()).toBe(true)
    await w.find('.ef-expand input').setValue(false)
    await flushPromises()
    expect(w.find('.ef-expansion').exists()).toBe(false)
  })
})
