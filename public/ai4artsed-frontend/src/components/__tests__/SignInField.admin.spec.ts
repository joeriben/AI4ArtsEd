/**
 * The menu of the sign-in field (components/SignInField.vue): the admin's
 * menu is a course leader's. The admin's functions are tabs of the settings
 * (2026-11-22; project lead: „redundante Menüelemente sind verboten. kein
 * "Einstellungen" im der Kursleitung. Kurs ist Kurs, Admin ist Admin“).
 */
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'

const { auth, layer, feedbackModal, courses } = vi.hoisted(() => ({
  auth: {
    user: { id: 1, display_name: 'admin', identifier: 'admin' } as object | null,
    isAdmin: true, isParticipant: false, place: null, course: null, activeCourseId: null,
    fetchMe: vi.fn(), chooseCourse: vi.fn(), logout: vi.fn(),
  },
  layer: { open: vi.fn() },
  feedbackModal: { show: vi.fn() },
  courses: { list: vi.fn() },
}))
vi.mock('@/stores/labAuth', () => ({ useLabAuthStore: () => auth }))
vi.mock('../../stores/leaderLayer', () => ({ useLeaderLayerStore: () => layer }))
vi.mock('../../stores/feedbackModal', () => ({ useFeedbackModalStore: () => feedbackModal }))
vi.mock('@/services/labApi', () => ({ coursesApi: courses }))
vi.mock('@/router', () => ({ isPublicRoute: () => true }))
vi.mock('vue-router', () => ({ useRoute: () => ({ fullPath: '/' }), useRouter: () => ({ push: vi.fn() }) }))

import i18n from '@/i18n'
import SignInField from '../SignInField.vue'

let wrapper: VueWrapper | undefined

async function opened() {
  wrapper = mount(SignInField, { global: { plugins: [i18n], stubs: { RouterLink: true } } })
  await wrapper.find('.signin-field').trigger('click')
  await flushPromises()
  const items = wrapper.findAll('[role="menuitem"]').map((b) => b.text())
  wrapper.unmount()
  wrapper = undefined
  return items
}

beforeEach(() => {
  for (const f of [auth.fetchMe, auth.chooseCourse, auth.logout, layer.open, feedbackModal.show, courses.list]) f.mockReset()
  auth.isParticipant = false
  courses.list.mockResolvedValue({ data: { courses: [] } })
  auth.isAdmin = true
  i18n.global.locale.value = 'en'
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

describe('SignInField: the menu of the admin', () => {
  it('holds the items of a course leader and no item of its own', async () => {
    const admin = await opened()
    auth.isAdmin = false
    const leader = await opened()
    expect(admin).toEqual(leader)
    expect(admin).toContain('Course leader area')
    expect(admin).toContain('Feedback')
    expect(admin).not.toContain('Settings')
  })

  it('hides Feedback for a participant place session', async () => {
    auth.isAdmin = false
    auth.isParticipant = true
    const items = await opened()
    expect(items).not.toContain('Feedback')
  })
})
