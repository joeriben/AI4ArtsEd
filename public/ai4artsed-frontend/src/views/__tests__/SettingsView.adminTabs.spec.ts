/**
 * The admin's tabs of the settings (views/SettingsView.vue, 2026-11-22):
 * "Scheduling" and "Member management" at the end of the tab row, for a
 * session that acts as the admin; the settings open on "Scheduling" while
 * date requests wait.
 */
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { ref, reactive } from 'vue'

const { auth, requests } = vi.hoisted(() => ({
  auth: { isAdmin: true, fetchMe: (() => {}) as () => void },
  requests: { count: 0 },
}))
// Reactive as the stores are: the page follows a change of either.
const authState = reactive(auth)
const requestState = reactive(requests)
vi.mock('@/stores/labAuth', () => ({ useLabAuthStore: () => authState }))
vi.mock('@/stores/dateRequests', () => ({ useDateRequestsStore: () => requestState }))
vi.mock('@/composables/useChatModels', () => ({ useChatModels: () => ({ models: ref([]) }) }))

import i18n from '@/i18n'
import SettingsView from '../SettingsView.vue'

const STUBS = [
  'SettingsAuthModal', 'SessionExportView', 'MarkdownLiteText', 'ModelMatrixTab', 'BackendStatusTab',
  'ApiManagementTab', 'KnowledgeLibraryTab', 'LoraRegisterTab', 'CapabilityStrip', 'DsgvoBadge',
  'SchedulingTab', 'MemberManagementTab', 'FeedbackTab',
]

let wrapper: VueWrapper | undefined

async function opened() {
  wrapper = mount(SettingsView, {
    global: { plugins: [i18n], stubs: Object.fromEntries(STUBS.map((name) => [name, true])) },
  })
  await flushPromises()
  return wrapper
}

const tabs = () => wrapper!.findAll('.tab-btn').map((b) => b.text())
const active = () => wrapper!.find('.tab-btn.active').text()
/** Whether the container of a tab is shown (v-show). */
const shown = (tab: { element: Element }) => (tab.element.parentElement as HTMLElement).style.display !== 'none'

beforeEach(() => {
  authState.isAdmin = true
  authState.fetchMe = vi.fn()
  requestState.count = 0
  i18n.global.locale.value = 'en'
  // The settings are open; every other request of the page is refused.
  vi.stubGlobal('fetch', vi.fn(async (url: string) => (url.includes('check-auth')
    ? { ok: true, json: async () => ({ authenticated: true }) }
    : { ok: false, status: 503, json: async () => ({}) })))
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  vi.unstubAllGlobals()
})

describe('SettingsView: the admin\'s tabs', () => {
  it('stand at the end of the tab row for the admin', async () => {
    await opened()
    expect(tabs().slice(-4)).toEqual(['LoRAs', 'Scheduling', 'Member management', 'Reports'])
    expect(active()).toBe('Configuration')
    expect(wrapper!.findComponent({ name: 'MemberManagementTab' }).exists()).toBe(false)
    await wrapper!.findAll('.tab-btn').find((b) => b.text() === 'Member management')!.trigger('click')
    expect(shown(wrapper!.findComponent({ name: 'MemberManagementTab' }))).toBe(true)
  })

  it('keep the same "Member management" while another tab is shown', async () => {
    await opened()
    await wrapper!.findAll('.tab-btn').find((b) => b.text() === 'Member management')!.trigger('click')
    const members = wrapper!.findComponent({ name: 'MemberManagementTab' })
    await wrapper!.findAll('.tab-btn').find((b) => b.text() === 'Scheduling')!.trigger('click')
    expect(members.exists()).toBe(true)
    expect(shown(members)).toBe(false)
    await wrapper!.findAll('.tab-btn').find((b) => b.text() === 'Member management')!.trigger('click')
    const again = wrapper!.findComponent({ name: 'MemberManagementTab' })
    expect(again.vm).toBe(members.vm)
    expect(shown(again)).toBe(true)
  })

  it('are not there for a course leader who opened the settings with the settings password', async () => {
    authState.isAdmin = false
    requestState.count = 3
    await opened()
    expect(tabs()).not.toContain('Scheduling')
    expect(tabs()).not.toContain('Member management')
    expect(tabs()).not.toContain('Reports')
    expect(active()).toBe('Configuration')
    expect(wrapper!.findComponent({ name: 'SchedulingTab' }).exists()).toBe(false)
  })

  it('move to "Scheduling" when the number arrives after they opened, unless a tab was chosen', async () => {
    await opened()
    expect(active()).toBe('Configuration')
    requestState.count = 1
    await flushPromises()
    expect(active()).toBe('Scheduling')
    wrapper!.unmount()
    requestState.count = 0
    await opened()
    await wrapper!.findAll('.tab-btn').find((b) => b.text() === 'LoRAs')!.trigger('click')
    requestState.count = 1
    await flushPromises()
    expect(active()).toBe('LoRAs')
  })

  it('go back to the first tab when the sign-in stops being the admin\'s', async () => {
    await opened()
    await wrapper!.findAll('.tab-btn').find((b) => b.text() === 'Member management')!.trigger('click')
    authState.isAdmin = false
    await flushPromises()
    expect(active()).toBe('Configuration')
    expect(tabs()).not.toContain('Member management')
    expect(wrapper!.findComponent({ name: 'MemberManagementTab' }).exists()).toBe(false)
  })

  it('open on "Scheduling" while date requests wait', async () => {
    requestState.count = 2
    await opened()
    expect(active()).toBe('Scheduling')
    expect(wrapper!.findComponent({ name: 'SchedulingTab' }).exists()).toBe(true)
  })

  it('opens Reports tab for admin and resets on sign-out', async () => {
    await opened()
    await wrapper!.findAll('.tab-btn').find((b) => b.text() === 'Reports')!.trigger('click')
    expect(wrapper!.findComponent({ name: 'FeedbackTab' }).exists()).toBe(true)
    authState.isAdmin = false
    await flushPromises()
    expect(active()).toBe('Configuration')
    expect(wrapper!.findComponent({ name: 'FeedbackTab' }).exists()).toBe(false)
  })
})
