/**
 * The dates of a course on its page (views/educator/CourseEditor.vue,
 * 2026-11-21): the rows and their buttons, the taken dates of the other
 * courses, the overlap with the times in the form, and an archived course.
 * Since 2026-11-23 also the recurring dates, the autostart of a date and of a
 * series, and "Open access" for an approved date without autostart. Since
 * 2026-12-02 (UCD-615 Stage 3) "Open access" and "End access" beside the
 * course's state, and a date closed during its time that opens again.
 */
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'

const { api, auth } = vi.hoisted(() => ({
  api: {
    get: vi.fn(),
    palette: vi.fn(),
    availablePresets: vi.fn(),
    dates: vi.fn(),
    requestDate: vi.fn(),
    withdrawDate: vi.fn(),
    closeAccess: vi.fn(),
    requestSeries: vi.fn(),
    withdrawSeries: vi.fn(),
    setDateAutostart: vi.fn(),
    setSeriesAutostart: vi.fn(),
    startDate: vi.fn(),
    openAccess: vi.fn(),
  },
  auth: { isAdmin: false },
}))
vi.mock('@/services/labApi', () => ({ coursesApi: api }))
vi.mock('@/stores/labAuth', () => ({ useLabAuthStore: () => auth }))
vi.mock('@/stores/keptPerspectives', () => ({
  useKeptPerspectivesStore: () => ({ items: [], byId: () => undefined, load: async () => {} }),
}))
vi.mock('@/stores/leaderLayer', () => ({ useLeaderLayerStore: () => ({ open: vi.fn() }) }))
vi.mock('vue-router', () => ({
  useRoute: () => ({ params: { id: '1' } }),
  useRouter: () => ({ push: vi.fn() }),
}))

import i18n from '@/i18n'
import CourseEditor from '../CourseEditor.vue'
import { spanText } from '@/lib/dateSpan'

const at = (day: number, hour: number, minute = 0) => new Date(2026, 11, day, hour, minute).toISOString()
const local = (day: number, hour: number) => `2026-12-${String(day).padStart(2, '0')}T${String(hour).padStart(2, '0')}:00`

const course = (over: object = {}) => ({
  id: 1, name: 'Kunst 7b', description: '', safety_level: 'youth',
  educator_can_view_participant_works: false, archived: false, educators: [],
  place_count: 0, access_open: false, open_until: null, next_date: null,
  requested_count: 0, declined_count: 0, places: [], ...over,
})
const date = (id: number, state: string, over: object = {}) => ({
  id, starts_at: at(1, 9), ends_at: at(1, 13), state, running: false, reason: '',
  requested_at: at(1, 8), decided_at: null, ...over,
})
const taken = [{ starts_at: at(8, 8), ends_at: at(8, 14), state: 'approved' }]

let wrapper: VueWrapper | undefined

async function mounted(answer: object) {
  api.dates.mockResolvedValue({ data: answer })
  wrapper = mount(CourseEditor, { props: { courseId: 1 }, global: { plugins: [i18n], stubs: { RouterLink: true } } })
  await flushPromises()
  return wrapper
}

const rowButton = (n: number) => wrapper!.findAll('ul.date-rows li')[n]!.find('button')

beforeEach(() => {
  // The fixtures lie in December 2026; the page compares a date with the
  // clock (begun, in the past). The clock stands before all of them, so the
  // rows keep the state they were written for (2026-12-01: from 09:00 that
  // day the first row had begun and lost its button). Only Date is faked.
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date(2026, 10, 30, 12))
  for (const f of Object.values(api)) f.mockReset()
  auth.isAdmin = false
  api.get.mockResolvedValue({ data: { course: course() } })
  api.palette.mockResolvedValue({ data: { palette: [] } })
  api.availablePresets.mockResolvedValue({ data: { presets: [] } })
  i18n.global.locale.value = 'en'
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  vi.useRealTimers()
})

describe('CourseEditor: the dates of the course', () => {
  it('gives each row the button its state allows', async () => {
    const answer = {
      dates: [
        date(1, 'approved', { running: true }),
        date(2, 'approved'),
        date(3, 'requested'),
        date(4, 'declined', { reason: 'Am 08.12. läuft die Lehrerfortbildung.' }),
      ],
      busy: [], course: course(),
    }
    await mounted(answer)
    expect(rowButton(0).text()).toBe('End access')
    expect(rowButton(1).text()).toBe('Cancel')
    expect(rowButton(2).text()).toBe('Withdraw')
    expect(rowButton(3).exists()).toBe(false)
    expect(wrapper!.findAll('ul.date-rows li')[3]!.text()).toContain('Reason: Am 08.12. läuft die Lehrerfortbildung.')

    api.closeAccess.mockResolvedValueOnce({ data: answer })
    await rowButton(0).trigger('click')
    await flushPromises()
    expect(api.closeAccess).toHaveBeenCalledWith(1)
    api.withdrawDate.mockResolvedValueOnce({ data: answer })
    await rowButton(1).trigger('click')
    await flushPromises()
    expect(api.withdrawDate).toHaveBeenCalledWith(1, 2)
  })

  it('names the overlap with a taken date in one paragraph, and says the admin decides', async () => {
    await mounted({ dates: [], busy: taken, course: course() })
    expect(wrapper!.find('.taken li').text()).toContain('approved')
    expect(wrapper!.find('.clash').exists()).toBe(false)
    await wrapper!.find('#date-start').setValue(local(8, 13))
    await wrapper!.find('#date-end').setValue(local(8, 16))
    const clash = wrapper!.findAll('.clash')
    expect(clash).toHaveLength(1)
    expect(clash[0]!.text()).toBe(
      `The new date overlaps an approved date from ${spanText(at(8, 13), at(8, 14), 'en', true).from} to ${spanText(at(8, 13), at(8, 14), 'en', true).to}. The admin decides.`,
    )
    await wrapper!.find('#date-start').setValue(local(8, 14))
    expect(wrapper!.find('.clash').exists()).toBe(false)
  })

  it('shows the admin the taken dates as a course leader reads them', async () => {
    // Whose a date is stands in the settings, tab "Scheduling" (2026-11-22).
    auth.isAdmin = true
    await mounted({ dates: [], busy: [taken[0]], course: course() })
    expect(wrapper!.find('.taken').text()).toContain('(dates of other courses, without names)')
    await wrapper!.find('#date-start').setValue(local(8, 13))
    await wrapper!.find('#date-end').setValue(local(8, 16))
    expect(wrapper!.find('.clash').text()).toContain('The admin decides.')
  })

  it('says so where no other course has a date', async () => {
    await mounted({ dates: [], busy: [], course: course() })
    expect(wrapper!.find('.taken').text()).toContain('No other course has a date.')
  })

  it('asks for the date with the times of the form, as moments with their zone', async () => {
    await mounted({ dates: [], busy: [], course: course() })
    await wrapper!.find('#date-start').setValue(local(8, 13))
    await wrapper!.find('#date-end').setValue(local(8, 16))
    api.requestDate.mockResolvedValueOnce({ data: { dates: [date(5, 'requested')], busy: [], course: course() } })
    await wrapper!.findAll('button').find((b) => b.text() === 'Request date')!.trigger('click')
    await flushPromises()
    expect(api.requestDate).toHaveBeenCalledWith(1, at(8, 13), at(8, 16), true)
    expect(wrapper!.findAll('ul.date-rows li')).toHaveLength(1)
  })

  it('offers no button on an approved date that has begun but does not run', async () => {
    // An approved date in its time, on an archived course: it runs no date.
    const past = new Date(Date.now() - 3_600_000).toISOString()
    const ahead = new Date(Date.now() + 3_600_000).toISOString()
    await mounted({
      dates: [date(1, 'approved', { starts_at: past, ends_at: ahead })],
      busy: [], course: course({ archived: true }),
    })
    expect(rowButton(0).exists()).toBe(false)
  })

  it('names the approved date of the course a new date replaces', async () => {
    await mounted({ dates: [date(1, 'approved', { starts_at: at(8, 9), ends_at: at(8, 13) })], busy: [], course: course() })
    await wrapper!.find('#date-start').setValue(local(8, 9))
    await wrapper!.find('#date-end').setValue(local(8, 16))
    const span = wrapper!.findAll('.date-rows li')[0]!.find('.date-when').text()
    expect(wrapper!.text()).toContain(`Once approved, the new date replaces the approved date ${span}.`)
    await wrapper!.find('#date-start').setValue(local(8, 13))
    expect(wrapper!.text()).not.toContain('replaces the approved date')
    // The admin's date is a request as well (2026-11-22).
    auth.isAdmin = true
    await wrapper!.find('#date-start').setValue(local(8, 12))
    expect(wrapper!.text()).toContain(`Once approved, the new date replaces the approved date ${span}.`)
  })

  it('takes the form away on an archived course', async () => {
    api.get.mockResolvedValue({ data: { course: course({ archived: true }) } })
    await mounted({ dates: [], busy: [], course: course({ archived: true }) })
    expect(wrapper!.text()).toContain('The course is archived.')
    expect(wrapper!.find('#date-start').exists()).toBe(false)
    expect(wrapper!.find('.taken').exists()).toBe(false)
  })
})

const chip = (label: string) => wrapper!.findAll('button.chip-select-option').find((b) => b.text() === label)!
const button = (label: string) => wrapper!.findAll('button').find((b) => b.text() === label)!

/** The form of a series from the start date to the end date, from the start
 *  time to the end time; the weekday is the start date's. */
async function seriesForm(first: number, last: number, from: string, to: string) {
  await chip('Recurring dates').trigger('click')
  await wrapper!.find('#series-first').setValue(`2026-12-${String(first).padStart(2, '0')}`)
  await wrapper!.find('#series-last').setValue(`2026-12-${String(last).padStart(2, '0')}`)
  await wrapper!.find('#series-from').setValue(from)
  await wrapper!.find('#series-to').setValue(to)
}

describe('CourseEditor: autostart and recurring dates (2026-11-23)', () => {
  it('asks for a date without autostart once the box is cleared', async () => {
    await mounted({ dates: [], busy: [], course: course(), room: 100 })
    const box = wrapper!.find('.date-form input[type=checkbox]')
    expect((box.element as HTMLInputElement).checked).toBe(true)
    await box.setValue(false)
    await wrapper!.find('#date-start').setValue(local(8, 13))
    await wrapper!.find('#date-end').setValue(local(8, 16))
    api.requestDate.mockResolvedValueOnce({ data: { dates: [], busy: [], course: course(), room: 99 } })
    await button('Request date').trigger('click')
    await flushPromises()
    expect(api.requestDate).toHaveBeenCalledWith(1, at(8, 13), at(8, 16), false)
  })

  it('counts the dates of a series on the weekdays chosen and asks for them at once', async () => {
    await mounted({ dates: [], busy: [], course: course(), room: 100 })
    // 2026-12-07 is a Monday: the start date names it.
    await seriesForm(7, 21, '09:00', '11:00')
    expect(chip('Mon').classes()).toContain('selected')
    expect(wrapper!.text()).toContain('3 dates, the first')
    await chip('Wed').trigger('click')
    expect(wrapper!.text()).toContain('5 dates, the first')
    await chip('Wed').trigger('click')
    api.requestSeries.mockResolvedValueOnce({ data: { dates: [], busy: [], course: course(), room: 97 } })
    await button('Request dates').trigger('click')
    await flushPromises()
    expect(api.requestSeries).toHaveBeenCalledWith(1, [
      { starts_at: at(7, 9), ends_at: at(7, 11) },
      { starts_at: at(14, 9), ends_at: at(14, 11) },
      { starts_at: at(21, 9), ends_at: at(21, 11) },
    ], true)
    expect((wrapper!.find('#series-first').element as HTMLInputElement).value).toBe('')
  })

  it('says what keeps a series from being asked for', async () => {
    await mounted({ dates: [], busy: [], course: course(), room: 2 })
    await seriesForm(7, 21, '11:00', '09:00')
    expect(wrapper!.find('.date-form .clash').text()).toBe('The end time has to lie after the start time.')
    expect(button('Request dates').attributes('disabled')).toBeDefined()
    await wrapper!.find('#series-to').setValue('12:00')
    expect(wrapper!.find('.date-form .clash').text()).toBe(
      'The series holds more dates than fit: the course takes 2 more dates ahead.')
    await wrapper!.find('#series-last').setValue('2026-12-06')
    expect(wrapper!.find('.date-form .clash').text()).toBe('The end date has to lie on or after the start date.')
  })

  it('names the taken dates and the approved dates of the course a series overlaps', async () => {
    await mounted({
      dates: [date(1, 'approved', { starts_at: at(14, 10), ends_at: at(14, 12) })],
      busy: [{ starts_at: at(7, 8), ends_at: at(7, 10), state: 'requested' }],
      course: course(), room: 99,
    })
    await seriesForm(7, 21, '09:00', '11:00')
    expect(wrapper!.find('.taken .clash').text()).toContain('A date of the series overlaps a requested date from')
    const span = wrapper!.findAll('.date-rows li')[0]!.find('.date-when').text()
    expect(wrapper!.text()).toContain(`Once approved, a date of the series replaces the approved date ${span}.`)
  })

  it('shows the dates of a series under its head, which switches their autostart and withdraws them', async () => {
    const answer = {
      dates: [
        date(1, 'requested', { series_id: 's1', autostart: true, starts_at: at(7, 9), ends_at: at(7, 11) }),
        date(2, 'approved', { series_id: 's1', autostart: true, starts_at: at(14, 9), ends_at: at(14, 11) }),
        date(3, 'approved', { autostart: false, starts_at: at(15, 9), ends_at: at(15, 11) }),
      ],
      busy: [], course: course(), room: 97,
    }
    wrapper = mount(CourseEditor, { props: { courseId: 1 }, attachTo: document.body, global: { plugins: [i18n], stubs: { RouterLink: true } } })
    api.dates.mockResolvedValue({ data: answer })
    await flushPromises()
    const rows = () => wrapper!.findAll('ul.date-rows li')
    expect(rows()).toHaveLength(4)
    expect(rows()[0]!.text()).toContain('Series of 2 dates')
    expect(rows()[1]!.classes()).toContain('in-series')
    expect(rows()[3]!.classes()).not.toContain('in-series')
    // The dates of a series carry no box of their own; the head carries it.
    expect(rows()[1]!.find('input[type=checkbox]').exists()).toBe(false)

    api.setSeriesAutostart.mockResolvedValueOnce({ data: answer })
    await rows()[0]!.find('input[type=checkbox]').setValue(false)
    await flushPromises()
    expect(api.setSeriesAutostart).toHaveBeenCalledWith(1, 's1', false)
    api.setDateAutostart.mockResolvedValueOnce({ data: answer })
    expect((rows()[3]!.find('input[type=checkbox]').element as HTMLInputElement).checked).toBe(false)
    await rows()[3]!.find('input[type=checkbox]').setValue(true)
    await flushPromises()
    expect(api.setDateAutostart).toHaveBeenCalledWith(1, 3, true)

    await rows()[0]!.find('button').trigger('click')
    expect(api.withdrawSeries).not.toHaveBeenCalled()
    expect(document.body.querySelector('.action-confirm-row')?.textContent).toContain('Withdraw 2 dates of this series?')
    api.withdrawSeries.mockResolvedValueOnce({ data: { ...answer, dates: [answer.dates[2]] } })
    document.body.querySelector<HTMLButtonElement>('.action-confirm-row button')!.click()
    await flushPromises()
    expect(api.withdrawSeries).toHaveBeenCalledWith(1, 's1')
    expect(rows()).toHaveLength(1)
  })

  it('opens the course for an approved date without autostart during its time', async () => {
    const past = new Date(Date.now() - 3_600_000).toISOString()
    const ahead = new Date(Date.now() + 3_600_000).toISOString()
    const startable = date(1, 'approved', { autostart: false, startable: true, starts_at: past, ends_at: ahead })
    await mounted({ dates: [startable], busy: [], course: course(), room: 99 })
    expect(rowButton(0).text()).toBe('Open access')
    expect(wrapper!.findAll('ul.date-rows li')[0]!.find('input[type=checkbox]').exists()).toBe(false)
    api.startDate.mockResolvedValueOnce({
      data: { dates: [{ ...startable, startable: false, running: true }], busy: [], course: course(), room: 99 },
    })
    await rowButton(0).trigger('click')
    await flushPromises()
    expect(api.startDate).toHaveBeenCalledWith(1, 1)
    expect(rowButton(0).text()).toBe('End access')
  })
})

describe('CourseEditor: opening and closing with one click (UCD-615 Stage 3)', () => {
  const past = () => new Date(Date.now() - 3_600_000).toISOString()
  const ahead = () => new Date(Date.now() + 3_600_000).toISOString()
  const stateButton = () => wrapper!.find('.places .status button')

  it('opens a date closed during its time again, beside the state and in its row', async () => {
    const closed = date(1, 'approved', {
      autostart: true, startable: true, starts_at: past(), ends_at: ahead(), ended_early_at: past(),
    })
    await mounted({ dates: [closed], busy: [], course: course(), room: 99 })
    expect(rowButton(0).text()).toBe('Open access')
    expect(stateButton().text()).toBe('Open access')

    const open = course({ access_open: true, open_until: closed.ends_at })
    api.openAccess.mockResolvedValueOnce({
      data: { dates: [{ ...closed, startable: false, running: true, ended_early_at: null }], busy: [], course: open, room: 99 },
    })
    await stateButton().trigger('click')
    await flushPromises()
    expect(api.openAccess).toHaveBeenCalledWith(1)
    expect(stateButton().text()).toBe('End access')
    expect(rowButton(0).text()).toBe('End access')

    api.closeAccess.mockResolvedValueOnce({ data: { dates: [closed], busy: [], course: course(), room: 99 } })
    await stateButton().trigger('click')
    await flushPromises()
    expect(api.closeAccess).toHaveBeenCalledWith(1)
    expect(stateButton().text()).toBe('Open access')
  })

  it('offers a leader nothing beside the state where no date is in its time', async () => {
    const later = date(1, 'approved', { autostart: true, startable: false })
    await mounted({ dates: [later], busy: [], course: course(), room: 99 })
    expect(stateButton().exists()).toBe(false)
  })

  it('lets the admin open a course without a date in its time', async () => {
    auth.isAdmin = true
    await mounted({ dates: [], busy: [], course: course(), room: 99 })
    expect(stateButton().text()).toBe('Open access')

    const made = date(7, 'approved', {
      autostart: true, startable: false, running: true, starts_at: past(), ends_at: ahead(),
    })
    api.openAccess.mockResolvedValueOnce({
      data: { date: made, dates: [made], busy: [], course: course({ access_open: true, open_until: made.ends_at }), room: 98 },
    })
    await stateButton().trigger('click')
    await flushPromises()
    expect(api.openAccess).toHaveBeenCalledWith(1)
    expect(stateButton().text()).toBe('End access')
    expect(rowButton(0).text()).toBe('End access')
  })

  it('names the refusal and shows the dates as they stand', async () => {
    auth.isAdmin = true
    await mounted({ dates: [], busy: [], course: course(), room: 99 })
    api.openAccess.mockRejectedValueOnce({
      response: { status: 409, data: { error: 'this course takes no more dates ahead' } },
    })
    await stateButton().trigger('click')
    await flushPromises()
    expect(wrapper!.text()).toContain('this course takes no more dates ahead')
    expect(api.dates).toHaveBeenCalledTimes(2)
  })

  it('offers nothing beside the state of an archived course, to the admin neither', async () => {
    auth.isAdmin = true
    api.get.mockResolvedValue({ data: { course: course({ archived: true }) } })
    await mounted({ dates: [], busy: [], course: course({ archived: true }), room: 0 })
    expect(stateButton().exists()).toBe(false)
  })
})
