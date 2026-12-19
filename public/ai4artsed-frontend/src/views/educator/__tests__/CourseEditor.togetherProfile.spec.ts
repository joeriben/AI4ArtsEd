/**
 * CourseEditor — three-state Together role profile selector (UCD-688, 2026-12-07).
 *   - workshop (default)
 *   - inquiry (fixed teaching-research across the course)
 *   - inquiry_switchable (toggleable inside SurfaceGear on Together)
 */
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'

const { api, auth } = vi.hoisted(() => ({
  api: {
    get: vi.fn(),
    update: vi.fn(),
    palette: vi.fn(),
    availablePresets: vi.fn(),
    dates: vi.fn(),
  },
  auth: {
    isAdmin: false,
    activeCourseId: 7 as number | null,
    fetchMe: vi.fn(async () => {}),
  },
}))

vi.mock('@/services/labApi', () => ({ coursesApi: api }))
vi.mock('@/stores/labAuth', () => ({ useLabAuthStore: () => auth }))
vi.mock('@/stores/keptPerspectives', () => ({
  useKeptPerspectivesStore: () => ({ items: [], byId: () => undefined, load: async () => {} }),
}))
vi.mock('@/stores/leaderLayer', () => ({ useLeaderLayerStore: () => ({ open: vi.fn() }) }))
vi.mock('vue-router', () => ({
  useRoute: () => ({ params: { id: '7' } }),
  useRouter: () => ({ push: vi.fn() }),
}))

import i18n from '@/i18n'
import CourseEditor from '../CourseEditor.vue'

const makeCourse = (over: Record<string, unknown> = {}) => ({
  id: 7,
  name: 'Forschungsseminar',
  description: '',
  safety_level: 'youth',
  together_profile: 'workshop',
  educator_can_view_participant_works: true,
  archived: false,
  educators: [],
  place_count: 5,
  access_open: true,
  open_until: null,
  next_date: null,
  requested_count: 0,
  declined_count: 0,
  places: [],
  ...over,
})

let wrapper: VueWrapper | undefined

beforeEach(() => {
  for (const f of Object.values(api)) f.mockReset()
  auth.fetchMe.mockClear()
  auth.activeCourseId = 7
  api.get.mockResolvedValue({ data: { course: makeCourse() } })
  api.palette.mockResolvedValue({ data: { palette: [] } })
  api.availablePresets.mockResolvedValue({ data: { presets: [] } })
  api.dates.mockResolvedValue({ data: { dates: [], busy: [], course: makeCourse() } })
  i18n.global.locale.value = 'de'
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

describe('CourseEditor — Together role profile selector (UCD-688)', () => {
  it('renders all three profile states, saves changes via coursesApi.update, and refreshes active auth session', async () => {
    wrapper = mount(CourseEditor, {
      props: { courseId: 7 },
      global: { plugins: [i18n], stubs: { RouterLink: true } },
    })
    await flushPromises()

    const select = wrapper.find('[data-test="together-profile-select"]')
    expect(select.exists()).toBe(true)
    const options = select.findAll('option').map(o => o.attributes('value'))
    expect(options).toEqual(['workshop', 'inquiry', 'inquiry_switchable'])
    expect((select.element as HTMLSelectElement).value).toBe('workshop')
    expect(wrapper.find('[data-test="together-profile-help"]').text()).toContain('2–4 Sätze')

    api.update.mockResolvedValueOnce({
      data: { course: makeCourse({ together_profile: 'inquiry_switchable' }) },
    })
    await select.setValue('inquiry_switchable')
    await flushPromises()

    expect(api.update).toHaveBeenCalledWith(7, {
      title: 'Forschungsseminar',
      safety_level: 'youth',
      together_profile: 'inquiry_switchable',
      educator_can_view_participant_works: true,
    })
    expect(auth.fetchMe).toHaveBeenCalledTimes(1)
    expect(wrapper.find('[data-test="together-profile-help"]').text()).toContain('Zahnradmenü')

    api.update.mockResolvedValueOnce({
      data: { course: makeCourse({ together_profile: 'inquiry' }) },
    })
    await select.setValue('inquiry')
    await flushPromises()

    expect(api.update).toHaveBeenLastCalledWith(7, expect.objectContaining({ together_profile: 'inquiry' }))
    expect(wrapper.find('[data-test="together-profile-help"]').text()).toContain('Orientierung für eigene Untersuchungen')
  })
})
