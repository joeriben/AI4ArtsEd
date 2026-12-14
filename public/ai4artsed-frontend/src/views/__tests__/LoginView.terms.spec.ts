import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { reactive } from 'vue'

const { auth, push } = vi.hoisted(() => ({
  auth: {
    loading: false,
    error: null as string | null,
    retryAfter: null as number | null,
    courseClosed: false,
    isAuthenticated: false,
    isEducator: false,
    isParticipant: false,
    termsRequired: null as string | null,
    passwordChange: null as string | null,
    login: vi.fn(),
    participantLogin: vi.fn(),
  },
  push: vi.fn(),
}))
const authState = reactive(auth)
vi.mock('@/stores/labAuth', () => ({ useLabAuthStore: () => authState }))
vi.mock('../../stores/labAuth', () => ({ useLabAuthStore: () => authState }))
vi.mock('vue-router', () => ({
  useRouter: () => ({ push, replace: vi.fn(), resolve: () => ({ meta: {} }) }),
  useRoute: () => ({ query: {} }),
}))

import i18n from '@/i18n'
import LoginView from '../LoginView.vue'

let wrapper: VueWrapper | undefined

function mountLogin() {
  wrapper = mount(LoginView, {
    global: {
      plugins: [i18n],
      stubs: {
        DatenschutzModal: {
          name: 'DatenschutzModal',
          props: ['modelValue'],
          template: '<div class="datenschutz-stub" :data-open="String(modelValue)" />',
        },
      },
    },
  })
  return wrapper
}

beforeEach(() => {
  authState.loading = false
  authState.error = null
  authState.termsRequired = null
  authState.passwordChange = null
  authState.isAuthenticated = false
  authState.login.mockReset()
  authState.participantLogin.mockReset()
  push.mockReset()
  i18n.global.locale.value = 'de'
  localStorage.clear()
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

describe('LoginView: Baustein A (two checkboxes) and Baustein B (place notice)', () => {
  it('shows three-line device-only notice above place code without checkbox and opens DatenschutzModal directly', async () => {
    const w = mountLogin()
    const notice = w.find('.place-privacy-notice')
    expect(notice.exists()).toBe(true)
    expect(notice.text()).toContain('gerätebezogene Sitzungsdaten ohne Personenbezug')
    expect(notice.text()).toContain('wissenschaftliche Analysen, Publikationen und Vorträge')
    expect(notice.text().toLowerCase()).not.toContain('pseudonym')
    expect(w.findAll('input[type="checkbox"]')).toHaveLength(0)

    expect(w.find('.datenschutz-stub').attributes('data-open')).toBe('false')
    await notice.find('.inline-policy-link').trigger('click')
    expect(w.find('.datenschutz-stub').attributes('data-open')).toBe('true')
  })

  it('requires both checkboxes for TERMS_VERSION 2026-12-03 and links Datenschutzerklärung directly to DatenschutzModal', async () => {
    const w = mountLogin()
    await w.findAll('.tabs button')[0]!.trigger('click')
    await w.find('input[autocomplete="username"]').setValue('edu@example.org')
    await w.find('#sign-in-password').setValue('long-secret-password')
    authState.termsRequired = '2026-12-03'
    await flushPromises()

    const boxes = w.findAll('.terms input[type="checkbox"]')
    expect(boxes).toHaveLength(2)
    expect(w.find('.terms-privacy').text()).toContain('Datenschutz und wissenschaftliche Verwertung')
    expect(w.find('.terms-privacy').text()).toContain('ucdcae@fau.de')

    const submitBtn = w.find('button.primary')
    expect(submitBtn.attributes('disabled')).toBeDefined()

    // Clicking Datenschutzerklärung opens modal without toggling the second checkbox
    await w.find('.terms-privacy .inline-policy-link').trigger('click')
    expect(w.find('.datenschutz-stub').attributes('data-open')).toBe('true')
    expect((boxes[1]!.element as HTMLInputElement).checked).toBe(false)

    // Only first checkbox checked -> still disabled
    await boxes[0]!.setValue(true)
    expect(submitBtn.attributes('disabled')).toBeDefined()

    // Both checkboxes checked -> enabled and submits terms version 2026-12-03
    await boxes[1]!.setValue(true)
    expect(submitBtn.attributes('disabled')).toBeUndefined()

    authState.login.mockResolvedValue(true)
    await w.find('form').trigger('submit.prevent')
    await flushPromises()
    expect(authState.login).toHaveBeenCalledWith(
      'edu@example.org',
      'long-secret-password',
      { version: '2026-12-03', language: 'de' },
    )
  })
})
