import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { reactive } from 'vue'

const { auth } = vi.hoisted(() => ({
  auth: {
    user: { id: 2, role: 'educator', display_name: 'Kursleitung', identifier: 'edu@example.org', locale: 'de', is_active: true },
    terms: null as { version: string; language: string; accepted_at: string | null } | null,
    password: null as { changed_at: string | null; minimum: number } | null,
    fetchMe: vi.fn(),
  },
}))
const authState = reactive(auth)
vi.mock('@/stores/labAuth', () => ({ useLabAuthStore: () => authState }))
vi.mock('../stores/labAuth', () => ({ useLabAuthStore: () => authState }))

import i18n from '@/i18n'
import AccountView from '../AccountView.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  authState.fetchMe.mockReset()
  i18n.global.locale.value = 'de'
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

describe('AccountView: versioned terms display', () => {
  it('shows only the single Usage Agreement block for historical version 2026-03-17', async () => {
    authState.terms = { version: '2026-03-17', language: 'de', accepted_at: '2026-11-18T10:00:00Z' }
    wrapper = mount(AccountView, { global: { plugins: [i18n] } })
    await flushPromises()

    expect(wrapper.find('.terms').exists()).toBe(true)
    expect(wrapper.find('.terms-privacy').exists()).toBe(false)
    expect(wrapper.findAll('.terms-sentence')).toHaveLength(1)
  })

  it('shows both consent blocks and both sentences for version 2026-12-03', async () => {
    authState.terms = { version: '2026-12-03', language: 'de', accepted_at: '2026-12-08T14:20:00Z' }
    wrapper = mount(AccountView, { global: { plugins: [i18n] } })
    await flushPromises()

    expect(wrapper.find('.terms').exists()).toBe(true)
    expect(wrapper.find('.terms-privacy').exists()).toBe(true)
    expect(wrapper.find('.terms-privacy').text()).toContain('Datenschutz und wissenschaftliche Verwertung')
    expect(wrapper.find('.terms-privacy').text()).toContain('ucdcae@fau.de')
    expect(wrapper.findAll('.terms-sentence')).toHaveLength(2)
  })
})
