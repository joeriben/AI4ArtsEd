/**
 * The course overview (views/educator/EducatorDashboard.vue): what a course
 * card says of its dates (2026-11-21), and that the admin finds none of the
 * admin's functions there (2026-11-22; they are tabs of the settings).
 * Since 2026-12-02 (UCD-615 Stage 3) a card opens and closes its course with
 * one click.
 */
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'

const { courses, auth, layer } = vi.hoisted(() => ({
  courses: { list: vi.fn(), create: vi.fn(), openAccess: vi.fn(), closeAccess: vi.fn() },
  auth: { isAdmin: true, user: { display_name: 'admin', identifier: 'admin' }, logout: vi.fn() },
  layer: { open: vi.fn() },
}))
vi.mock('@/services/labApi', () => ({ coursesApi: courses }))
vi.mock('@/stores/labAuth', () => ({ useLabAuthStore: () => auth }))
vi.mock('@/stores/leaderLayer', () => ({ useLeaderLayerStore: () => layer }))
vi.mock('vue-router', () => ({ useRouter: () => ({ push: vi.fn() }) }))

import i18n from '@/i18n'
import EducatorDashboard from '../EducatorDashboard.vue'
import { momentText, spanText } from '@/lib/dateSpan'

const at = (day: number, hour: number) => new Date(2026, 11, day, hour, 0).toISOString()
const range = (from: string, to: string) => {
  const s = spanText(from, to, 'en')
  return `${s.from} to ${s.to}`
}

const card = (over: object = {}) => ({
  id: 1, name: 'Kunst 7b', description: '', safety_level: 'youth',
  educator_can_view_participant_works: false, archived: false, educators: [], place_count: 24,
  access_open: false, open_until: null, next_date: null, requested_count: 0, declined_count: 0, ...over,
})

let wrapper: VueWrapper | undefined

async function mounted() {
  wrapper = mount(EducatorDashboard, { global: { plugins: [i18n], stubs: { RouterLink: true } } })
  await flushPromises()
  return wrapper
}

beforeEach(() => {
  for (const f of Object.values(courses)) f.mockReset()
  layer.open.mockReset()
  auth.isAdmin = true
  courses.list.mockResolvedValue({ data: { courses: [] } })
  i18n.global.locale.value = 'en'
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

describe('EducatorDashboard: nothing of the admin', () => {
  it('shows the admin neither the date requests nor the user list', async () => {
    courses.list.mockResolvedValue({ data: { courses: [card()] } })
    await mounted()
    expect(wrapper!.find('h1').text()).toBe('Course leader area')
    expect(wrapper!.find('.card h3').text()).toBe('Kunst 7b')
    expect(wrapper!.find('.date-admin').exists()).toBe(false)
    expect(wrapper!.text()).not.toContain('Date requests')
  })
})

describe('EducatorDashboard: the course card', () => {
  it('names the open span, the next date, the requests and the declined dates', async () => {
    courses.list.mockResolvedValue({ data: { courses: [card({
      access_open: true, open_until: at(24, 13),
      next_date: { starts_at: at(24, 9), ends_at: at(24, 13), running: true },
      requested_count: 1, declined_count: 2,
    })] } })
    await mounted()
    const text = wrapper!.find('.card .access').text()
    expect(text).toContain(`Access open until ${momentText(at(24, 13), 'en')}`)
    expect(text).toContain(`Next date: ${range(at(24, 9), at(24, 13))}`)
    expect(text).toContain('1 date requested')
    expect(text).toContain('2 dates declined')
  })

  it('says where no date is approved', async () => {
    courses.list.mockResolvedValue({ data: { courses: [card()] } })
    await mounted()
    expect(wrapper!.find('.card .access').text()).toBe('No date approved')
  })
})

describe('EducatorDashboard: opening and closing from the card (UCD-615 Stage 3)', () => {
  const button = () => wrapper!.find('.card .card-actions button')
  const waiting = { starts_at: at(24, 9), ends_at: at(24, 13), running: false, startable: true }

  it('opens a course whose date in its time waits, without opening the course page', async () => {
    auth.isAdmin = false
    courses.list.mockResolvedValue({ data: { courses: [card({ next_date: waiting })] } })
    await mounted()
    expect(button().text()).toBe('Open access')
    courses.openAccess.mockResolvedValueOnce({ data: { dates: [], busy: [], room: 99, course: card({
      access_open: true, open_until: at(24, 13), next_date: { ...waiting, running: true, startable: false },
    }) } })
    await button().trigger('click')
    await flushPromises()
    expect(courses.openAccess).toHaveBeenCalledWith(1)
    expect(layer.open).not.toHaveBeenCalled()
    expect(wrapper!.find('.card .access').text()).toContain(`Access open until ${momentText(at(24, 13), 'en')}`)
    expect(button().text()).toBe('End access')

    courses.closeAccess.mockResolvedValueOnce({ data: { dates: [], busy: [], room: 99, course: card({ next_date: waiting }) } })
    await button().trigger('click')
    await flushPromises()
    expect(courses.closeAccess).toHaveBeenCalledWith(1)
    expect(button().text()).toBe('Open access')
  })

  it('offers a leader nothing where no date is in its time, and the admin the opening', async () => {
    auth.isAdmin = false
    courses.list.mockResolvedValue({ data: { courses: [card()] } })
    await mounted()
    expect(button().exists()).toBe(false)
    wrapper!.unmount()

    auth.isAdmin = true
    await mounted()
    expect(button().text()).toBe('Open access')
  })

  it('names a refusal and shows the course as the refusal answered it', async () => {
    courses.list.mockResolvedValue({ data: { courses: [card()] } })
    await mounted()
    courses.openAccess.mockRejectedValueOnce({ response: { status: 409, data: {
      error: 'this course takes no more dates ahead', course: card({ requested_count: 3 }),
    } } })
    await button().trigger('click')
    await flushPromises()
    expect(wrapper!.find('.err').text()).toBe('this course takes no more dates ahead')
    expect(wrapper!.find('.card .access').text()).toContain('3 dates requested')
  })

  it('offers nothing on an archived course', async () => {
    courses.list.mockResolvedValue({ data: { courses: [card({ archived: true })] } })
    await mounted()
    expect(button().exists()).toBe(false)
  })
})
