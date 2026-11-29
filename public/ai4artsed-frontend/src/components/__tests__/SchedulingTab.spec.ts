/**
 * The tab "Scheduling" of the settings (components/SchedulingTab.vue,
 * 2026-11-22): the admin's requests and approved dates, and the number on
 * the gear that every listing sets. Since 2026-11-23 also a series of dates,
 * requested together and decided together or date by date.
 */
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'

const { adminDates, requests } = vi.hoisted(() => ({
  adminDates: {
    list: vi.fn(), approve: vi.fn(), decline: vi.fn(), revoke: vi.fn(),
    approveSeries: vi.fn(), declineSeries: vi.fn(),
  },
  requests: { set: vi.fn() },
}))
vi.mock('@/services/labApi', () => ({ adminCourseDatesApi: adminDates }))
vi.mock('@/stores/dateRequests', () => ({ useDateRequestsStore: () => requests }))

import i18n from '@/i18n'
import SchedulingTab from '../SchedulingTab.vue'
import { momentText, spanText } from '@/lib/dateSpan'

const at = (day: number, hour: number) => new Date(2026, 11, day, hour, 0).toISOString()
const range = (from: string, to: string) => {
  const s = spanText(from, to, 'en')
  return `${s.from} to ${s.to}`
}

const request = (over: object = {}) => ({
  id: 7, starts_at: at(24, 11), ends_at: at(24, 15), state: 'requested', running: false, reason: '',
  requested_at: at(21, 11), decided_at: null,
  course: { id: 2, name: 'Medienwerkstatt', safety_level: 'kids', place_count: 12, leaders: ['lehrkraft2'] },
  overlaps: [], replaces: [], ...over,
})

let wrapper: VueWrapper | undefined

async function mounted() {
  wrapper = mount(SchedulingTab, { global: { plugins: [i18n] } })
  await flushPromises()
  return wrapper
}

beforeEach(() => {
  for (const f of [...Object.values(adminDates), requests.set]) f.mockReset()
  adminDates.list.mockResolvedValue({ data: { requests: [], approved: [] } })
  i18n.global.locale.value = 'en'
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

describe('SchedulingTab: the admin decides the dates', () => {
  it('shows the heading of the requests also while none waits', async () => {
    await mounted()
    expect(wrapper!.find('.date-admin h2').text()).toBe('Date requests (0)')
    expect(wrapper!.find('.date-admin').text()).toContain('No request waits.')
  })

  it('shows a request with its course, its overlaps and the date it replaces', async () => {
    adminDates.list.mockResolvedValue({ data: { requests: [request({
      overlaps: [{
        course: { id: 1, name: 'Kunst 7b' }, leaders: [], state: 'approved',
        starts_at: at(24, 9), ends_at: at(24, 13), overlap_from: at(24, 11), overlap_to: at(24, 13),
      }],
      replaces: [{ starts_at: at(24, 10), ends_at: at(24, 12) }],
    })], approved: [] } })
    await mounted()
    const text = wrapper!.find('.req').text()
    expect(text).toContain('Medienwerkstatt')
    expect(text).toContain(`Course leader: lehrkraft2 · 12 places · kids · requested on ${momentText(at(21, 11), 'en')}`)
    // A course without a leader account is named without empty brackets.
    expect(text).toContain(
      `Overlap from ${spanText(at(24, 11), at(24, 13), 'en', true).from} to ${spanText(at(24, 11), at(24, 13), 'en', true).to} with “Kunst 7b”, approved, ${range(at(24, 9), at(24, 13))}.`,
    )
    expect(text).not.toContain('()')
    expect(text).toContain(`Replaces the approved date ${range(at(24, 10), at(24, 12))}.`)
    expect(text).not.toContain('No overlap.')
  })

  it('approves a request and shows the listing the answer brings', async () => {
    adminDates.list.mockResolvedValue({ data: { requests: [request()], approved: [] } })
    await mounted()
    adminDates.approve.mockResolvedValueOnce({ data: { requests: [], approved: [request({ state: 'approved' })] } })
    await wrapper!.findAll('.req button').find((b) => b.text() === 'Approve')!.trigger('click')
    await flushPromises()
    expect(adminDates.approve).toHaveBeenCalledWith(7)
    expect(requests.set).toHaveBeenLastCalledWith(0)
    expect(wrapper!.find('.req').exists()).toBe(false)
    expect(wrapper!.find('.approved li').text()).toContain('Medienwerkstatt · lehrkraft2')
  })

  it('declines with the reason typed beside the button', async () => {
    adminDates.list.mockResolvedValue({ data: { requests: [request()], approved: [] } })
    await mounted()
    adminDates.decline.mockResolvedValueOnce({ data: { requests: [], approved: [] } })
    await wrapper!.find('.req .reason').setValue('  Raum belegt  ')
    await wrapper!.findAll('.req button').find((b) => b.text() === 'Decline')!.trigger('click')
    await flushPromises()
    expect(adminDates.decline).toHaveBeenCalledWith(7, 'Raum belegt')
  })
})

describe('SchedulingTab: a decision that fails', () => {
  it('takes the listing a refusal brings and says why', async () => {
    adminDates.list.mockResolvedValue({ data: { requests: [request()], approved: [] } })
    await mounted()
    adminDates.approve.mockRejectedValueOnce({ response: { status: 409, data: {
      error: 'this date has changed meanwhile', requests: [], approved: [] } } })
    await wrapper!.findAll('.req button').find((b) => b.text() === 'Approve')!.trigger('click')
    await flushPromises()
    expect(wrapper!.find('.err').text()).toBe('this date has changed meanwhile')
    expect(wrapper!.find('.req').exists()).toBe(false)
    expect(adminDates.list).toHaveBeenCalledTimes(1)
  })

  it('draws no listing where neither the decision nor the reading went through', async () => {
    adminDates.list.mockResolvedValueOnce({ data: { requests: [request()], approved: [] } })
    await mounted()
    adminDates.approve.mockRejectedValueOnce(new Error('Network Error'))
    adminDates.list.mockRejectedValueOnce(new Error('Network Error'))
    await wrapper!.findAll('.req button').find((b) => b.text() === 'Approve')!.trigger('click')
    await flushPromises()
    expect(wrapper!.find('.err').text()).toBe('The decision could not be sent. The date requests could not be loaded.')
    expect(wrapper!.find('.date-admin').exists()).toBe(false)
  })

  it('takes an approval back', async () => {
    adminDates.list.mockResolvedValue({ data: { requests: [], approved: [request({ state: 'approved' })] } })
    await mounted()
    adminDates.revoke.mockResolvedValueOnce({ data: { requests: [], approved: [] } })
    await wrapper!.find('.approved button').trigger('click')
    await flushPromises()
    expect(adminDates.revoke).toHaveBeenCalledWith(7)
    expect(wrapper!.find('.approved').exists()).toBe(false)
  })
})

describe('SchedulingTab: a listing that could not be read', () => {
  it('says so and draws no empty list', async () => {
    adminDates.list.mockRejectedValue({ response: { data: { error: 'database locked' } } })
    await mounted()
    expect(wrapper!.find('.err').text()).toBe('database locked')
    expect(wrapper!.find('.date-admin').exists()).toBe(false)
  })
})

describe('SchedulingTab: the number on the gear', () => {
  it('is set from the listing the tab reads', async () => {
    adminDates.list.mockResolvedValue({ data: { requests: [request(), request({ id: 8 })], approved: [] } })
    await mounted()
    expect(requests.set).toHaveBeenCalledWith(2)
  })

  it('is set from the listing a refused decision brings', async () => {
    adminDates.list.mockResolvedValue({ data: { requests: [request()], approved: [] } })
    await mounted()
    adminDates.approve.mockRejectedValueOnce({ response: { status: 409, data: {
      error: 'this date has changed meanwhile', requests: [], approved: [] } } })
    await wrapper!.findAll('.req button').find((b) => b.text() === 'Approve')!.trigger('click')
    await flushPromises()
    expect(requests.set).toHaveBeenLastCalledWith(0)
  })

  it('is left as it was where no listing could be read', async () => {
    adminDates.list.mockRejectedValue({ response: { data: { error: 'database locked' } } })
    await mounted()
    expect(requests.set).not.toHaveBeenCalled()
  })
})

describe('SchedulingTab: a series of dates (2026-11-23)', () => {
  const series = () => [
    request({ id: 7, series_id: 's1', starts_at: at(7, 9), ends_at: at(7, 11) }),
    request({ id: 8, starts_at: at(9, 9), ends_at: at(9, 11), course: { id: 3, name: 'Fotokurs', safety_level: 'youth', place_count: 8, leaders: [] } }),
    request({ id: 9, series_id: 's1', starts_at: at(14, 9), ends_at: at(14, 11) }),
  ]

  it('stands in one card, counted once on the gear', async () => {
    adminDates.list.mockResolvedValue({ data: { requests: series(), approved: [] } })
    await mounted()
    const cards = wrapper!.findAll('.req')
    expect(cards).toHaveLength(2)
    expect(cards[0]!.text()).toContain('Series of 2 dates')
    expect(cards[0]!.findAll('.series-date')).toHaveLength(2)
    expect(cards[0]!.text()).toContain(range(at(14, 9), at(14, 11)))
    expect(cards[1]!.text()).toContain('Fotokurs')
    expect(wrapper!.find('.date-admin h2').text()).toBe('Date requests (2)')
    expect(requests.set).toHaveBeenCalledWith(2)
  })

  it('is approved and declined as a whole, or date by date', async () => {
    adminDates.list.mockResolvedValue({ data: { requests: series(), approved: [] } })
    await mounted()
    const card = () => wrapper!.findAll('.req')[0]!
    const button = (label: string) => card().findAll('button').find((b) => b.text() === label)!

    adminDates.decline.mockResolvedValueOnce({ data: { requests: series(), approved: [] } })
    await card().find('.reason').setValue('Raum belegt')
    await card().findAll('.series-date button')[1]!.trigger('click')
    await flushPromises()
    expect(adminDates.decline).toHaveBeenCalledWith(9, 'Raum belegt')

    adminDates.declineSeries.mockResolvedValueOnce({ data: { requests: series(), approved: [] } })
    await button('Decline series').trigger('click')
    await flushPromises()
    expect(adminDates.declineSeries).toHaveBeenCalledWith('s1', 'Raum belegt')

    adminDates.approveSeries.mockResolvedValueOnce({ data: { requests: [series()[1]], approved: [] } })
    await button('Approve series').trigger('click')
    await flushPromises()
    expect(adminDates.approveSeries).toHaveBeenCalledWith('s1')
    expect(wrapper!.findAll('.req')).toHaveLength(1)
    expect(requests.set).toHaveBeenLastCalledWith(1)
  })
})
