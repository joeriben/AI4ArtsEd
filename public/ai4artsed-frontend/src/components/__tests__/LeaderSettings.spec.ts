/**
 * The settings of a course leader's account (components/LeaderSettings.vue):
 * the visible AI sign, the band under a printed picture, how far the model chip
 * of the Flow goes, the password, and the agreement to the conditions.
 */
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { reactive } from 'vue'

const { auth } = vi.hoisted(() => ({
  auth: {
    user: { id: 2, role: 'educator', display_name: 'Kursleitung', identifier: 'edu@example.org', locale: 'de', is_active: true },
    terms: null as { version: string; language: string; accepted_at: string | null } | null,
    password: null as { changed_at: string | null; minimum: number } | null,
    fetchMe: vi.fn(),
    ownAiSign: null as 'chip' | 'band' | null,
    chooseAiSign: vi.fn(),
    ownPrintBand: null as string[] | null,
    choosePrintBand: vi.fn(),
    ownOutputLimits: null as { image: string; video: string; seconds: boolean } | null,
    chooseOutputLimits: vi.fn(),
  },
}))
const authState = reactive(auth)
vi.mock('@/stores/labAuth', () => ({ useLabAuthStore: () => authState }))

import i18n from '@/i18n'
import LeaderSettings from '../LeaderSettings.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  authState.fetchMe.mockReset()
  authState.chooseAiSign.mockReset()
  authState.ownAiSign = null
  authState.choosePrintBand.mockReset()
  authState.ownPrintBand = null
  authState.chooseOutputLimits.mockReset()
  authState.ownOutputLimits = null
  authState.user.role = 'educator'
  i18n.global.locale.value = 'de'
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

describe('LeaderSettings: versioned terms display', () => {
  it('shows only the single Usage Agreement block for historical version 2026-03-17', async () => {
    authState.terms = { version: '2026-03-17', language: 'de', accepted_at: '2026-11-18T10:00:00Z' }
    wrapper = mount(LeaderSettings, { global: { plugins: [i18n] } })
    await flushPromises()

    expect(wrapper.find('.terms').exists()).toBe(true)
    expect(wrapper.find('.terms-privacy').exists()).toBe(false)
    expect(wrapper.findAll('.terms-sentence')).toHaveLength(1)
  })

  it('shows both consent blocks and both sentences for version 2026-12-03', async () => {
    authState.terms = { version: '2026-12-03', language: 'de', accepted_at: '2026-12-08T14:20:00Z' }
    wrapper = mount(LeaderSettings, { global: { plugins: [i18n] } })
    await flushPromises()

    expect(wrapper.find('.terms').exists()).toBe(true)
    expect(wrapper.find('.terms-privacy').exists()).toBe(true)
    expect(wrapper.find('.terms-privacy').text()).toContain('Datenschutz und wissenschaftliche Verwertung')
    expect(wrapper.find('.terms-privacy').text()).toContain('ucdcae@fau.de')
    expect(wrapper.findAll('.terms-sentence')).toHaveLength(2)
  })
})

describe('LeaderSettings: the visible AI sign', () => {
  const shown = () => {
    wrapper = mount(LeaderSettings, { global: { plugins: [i18n] } })
    return wrapper
  }

  it('is switched on as the band, and off again', async () => {
    const page = shown()
    const box = page.find<HTMLInputElement>('[data-test="ai-sign"]')
    expect(box.element.checked).toBe(false)
    expect(page.findAll('.chip-select-option')).toHaveLength(0)
    authState.chooseAiSign.mockImplementation(async (form: 'chip' | 'band' | null) => { authState.ownAiSign = form })
    await box.setValue(true)
    await flushPromises()
    expect(authState.chooseAiSign).toHaveBeenLastCalledWith('band')
    expect(box.element.checked).toBe(true)
    await box.setValue(false)
    await flushPromises()
    expect(authState.chooseAiSign).toHaveBeenLastCalledWith(null)
    expect(box.element.checked).toBe(false)
  })

  it('takes the tick back where the server refuses it', async () => {
    const page = shown()
    const box = page.find<HTMLInputElement>('[data-test="ai-sign"]')
    authState.chooseAiSign.mockRejectedValueOnce(new Error('Network Error'))
    await box.setValue(true)
    await flushPromises()
    expect(box.element.checked).toBe(false)
    expect(page.find('.error').text()).toBe('Network Error')
  })

  it('offers the two forms, and says what the server refuses', async () => {
    authState.ownAiSign = 'band'
    const page = shown()
    const forms = page.findAll('.chip-select-option')
    expect(forms.map((f) => f.text())).toEqual(['Chip im Bild unten rechts', 'Bande unterhalb'])
    expect(forms[1]!.classes()).toContain('selected')
    authState.chooseAiSign.mockRejectedValueOnce(new Error('Network Error'))
    await forms[0]!.trigger('click')
    await flushPromises()
    expect(authState.chooseAiSign).toHaveBeenLastCalledWith('chip')
    expect(page.find('.error').text()).toBe('Network Error')
  })

  it('asks an admin for no password: it is set on the server', () => {
    expect(shown().find('.password').exists()).toBe(true)
    wrapper!.unmount()
    authState.user.role = 'admin'
    expect(shown().find('.password').exists()).toBe(false)
    expect(wrapper!.find('[data-test="ai-sign"]').exists()).toBe(true)
  })
})

describe('LeaderSettings: the band under a printed picture', () => {
  const EVERY = ['original', 'interception', 'model', 'numbers', 'date']
  const shown = () => {
    wrapper = mount(LeaderSettings, { global: { plugins: [i18n] } })
    return wrapper
  }

  it('is switched on with every part, and off again', async () => {
    const page = shown()
    const box = page.find<HTMLInputElement>('[data-test="print-band"]')
    expect(box.element.checked).toBe(false)
    expect(page.findAll('.chip-select-option')).toHaveLength(0)
    authState.choosePrintBand.mockImplementation(async (parts: string[] | null) => { authState.ownPrintBand = parts })
    await box.setValue(true)
    await flushPromises()
    expect(authState.choosePrintBand).toHaveBeenLastCalledWith(EVERY)
    expect(page.findAll('.chip-select-option.selected')).toHaveLength(5)
    await box.setValue(false)
    await flushPromises()
    expect(authState.choosePrintBand).toHaveBeenLastCalledWith(null)
    expect(box.element.checked).toBe(false)
  })

  it('takes a part out and keeps the band when none is left', async () => {
    authState.ownPrintBand = ['model']
    const page = shown()
    const parts = page.findAll('.chip-select-option')
    authState.choosePrintBand.mockImplementation(async (now: string[] | null) => { authState.ownPrintBand = now })
    await parts[0]!.trigger('click')
    await flushPromises()
    expect(authState.choosePrintBand).toHaveBeenLastCalledWith(['model', 'original'])
    authState.ownPrintBand = ['model']
    await flushPromises()
    await parts[2]!.trigger('click')
    await flushPromises()
    expect(authState.choosePrintBand).toHaveBeenLastCalledWith([])
    expect(page.find<HTMLInputElement>('[data-test="print-band"]').element.checked).toBe(true)
  })

  it('takes the tick back where the server refuses it', async () => {
    const page = shown()
    const box = page.find<HTMLInputElement>('[data-test="print-band"]')
    authState.choosePrintBand.mockRejectedValueOnce(new Error('Network Error'))
    await box.setValue(true)
    await flushPromises()
    expect(box.element.checked).toBe(false)
    expect(page.find('.error').text()).toBe('Network Error')
  })
})

describe('LeaderSettings: how far the model chip goes', () => {
  const shown = () => {
    authState.ownOutputLimits = { image: '2k', video: '480p', seconds: false }
    authState.chooseOutputLimits.mockImplementation(async (limits) => { authState.ownOutputLimits = limits })
    wrapper = mount(LeaderSettings, { global: { plugins: [i18n] } })
    return wrapper
  }

  it('offers the steps by medium and sends all three limits', async () => {
    const page = shown()
    const steps = page.findAll('.limit .chip-select-option')
    expect(steps.map((s) => s.text())).toEqual(['1k', '1.5k', '2k', '480p', '720p'])
    expect(page.findAll('.limit .selected').map((s) => s.text())).toEqual(['2k', '480p'])
    await steps[4]!.trigger('click')
    await flushPromises()
    expect(authState.chooseOutputLimits).toHaveBeenLastCalledWith({ image: '2k', video: '720p', seconds: false })
    const box = page.find<HTMLInputElement>('[data-test="choose-seconds"]')
    await box.setValue(true)
    await flushPromises()
    expect(authState.chooseOutputLimits).toHaveBeenLastCalledWith({ image: '2k', video: '720p', seconds: true })
    expect(box.element.checked).toBe(true)
  })

  it('takes the tick back where the server refuses it', async () => {
    const page = shown()
    const box = page.find<HTMLInputElement>('[data-test="choose-seconds"]')
    authState.chooseOutputLimits.mockRejectedValueOnce(new Error('Network Error'))
    await box.setValue(true)
    await flushPromises()
    expect(box.element.checked).toBe(false)
    expect(page.find('.error').text()).toBe('Network Error')
  })
})
