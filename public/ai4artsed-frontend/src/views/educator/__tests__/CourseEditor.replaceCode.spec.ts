/**
 * The leader's yes before the code of a place is replaced
 * (views/educator/CourseEditor.vue, 2026-09-24), and the codes in the rows of
 * their places, with "Copy", "Print" and "Fullscreen" under the list
 * (2026-11-22).
 */
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'

const { api } = vi.hoisted(() => ({
  api: {
    get: vi.fn(),
    palette: vi.fn(),
    availablePresets: vi.fn(),
    replacePlaceCode: vi.fn(),
    replaceAllCodes: vi.fn(),
    addPlaces: vi.fn(),
    deletionImpact: vi.fn(),
    dates: vi.fn(),
  },
}))
vi.mock('@/services/labApi', () => ({ coursesApi: api }))
vi.mock('@/stores/labAuth', () => ({ useLabAuthStore: () => ({ isAdmin: false }) }))
vi.mock('@/stores/keptPerspectives', () => ({
  useKeptPerspectivesStore: () => ({ items: [], byId: () => undefined, load: async () => {} }),
}))
vi.mock('@/stores/leaderLayer', () => ({ useLeaderLayerStore: () => ({ open: vi.fn() }) }))
vi.mock('vue-router', () => ({
  useRoute: () => ({ params: { id: '1' } }),
  useRouter: () => ({ push: vi.fn() }),
}))

import i18n from '@/i18n'
import type { CoursePlace } from '@/services/labApi'
import CourseEditor from '../CourseEditor.vue'

const issuedAt = '2026-09-24T13:23:00Z'
const course = () => ({
  id: 1, name: 'Viewing course', description: '', safety_level: 'kids',
  educator_can_view_participant_works: false, archived: false, educators: [],
  place_count: 3, access_open: false, open_until: null, next_date: null, requested_count: 0,
  places: [
    { number: 1, code: 'ACDEF', has_code: true, code_issued_at: issuedAt },
    { number: 2, code: 'GHJKM', has_code: true, code_issued_at: issuedAt },
    { number: 3, code: null, has_code: false, code_issued_at: null },
  ] as CoursePlace[],
})
/** The course as every other response carries it: without its places. */
const bare = () => {
  const { places: _places, ...rest } = course()
  return rest
}
const issued = (number: number) => ({
  data: { place: { number, code: 'KMNPQ', has_code: true, code_issued_at: issuedAt } },
})

function deferred<T>() {
  let resolve!: (value: T) => void
  const promise = new Promise<T>((r) => { resolve = r })
  return { promise, resolve }
}

let wrapper: VueWrapper | undefined
const row = () => document.body.querySelector('.action-confirm-row')
const rowButtons = () => [...document.body.querySelectorAll<HTMLButtonElement>('.action-confirm-row button')]
const listButton = (n: number) => wrapper!.findAll('ul.place-rows li')[n - 1]!.find('button')

async function mounted() {
  wrapper = mount(CourseEditor, { props: { courseId: 1 }, attachTo: document.body, global: { plugins: [i18n], stubs: { RouterLink: true } } })
  await flushPromises()
  return wrapper
}

beforeEach(() => {
  for (const f of Object.values(api)) f.mockReset()
  api.get.mockResolvedValue({ data: { course: course() } })
  api.palette.mockResolvedValue({ data: { palette: [] } })
  api.dates.mockResolvedValue({ data: { dates: [], busy: [], course: bare() } })
  api.availablePresets.mockResolvedValue({ data: { presets: [] } })
  i18n.global.locale.value = 'en'
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

describe('CourseEditor: replacing the code of a place', () => {
  it('asks first, and replaces the code at the yes', async () => {
    await mounted()
    await listButton(2).trigger('click')
    expect(api.replacePlaceCode).not.toHaveBeenCalled()
    expect(row()?.textContent).toContain(
      'Place 2 gets a new code. A device signed in with the old one is signed out.',
    )
    const [yes, cancel] = rowButtons()
    expect(yes!.textContent?.trim()).toBe('Replace code')
    expect(yes!.classList.contains('danger')).toBe(true)
    expect(cancel!.textContent?.trim()).toBe('Cancel')
    api.replacePlaceCode.mockResolvedValueOnce(issued(2))
    yes!.click()
    await flushPromises()
    expect(api.replacePlaceCode).toHaveBeenCalledWith(1, 2)
    expect(row()).toBeNull()
    const second = wrapper!.findAll('ul.place-rows li')[1]!
    expect(second.find('code').text()).toBe('KMNPQ')
    expect(wrapper!.text()).not.toContain('GHJKM')
  })

  it('"Cancel" replaces nothing', async () => {
    await mounted()
    await listButton(1).trigger('click')
    rowButtons()[1]!.click()
    await flushPromises()
    expect(row()).toBeNull()
    expect(api.replacePlaceCode).not.toHaveBeenCalled()
  })

  it('gives a place without a code its first at once', async () => {
    await mounted()
    api.replacePlaceCode.mockResolvedValueOnce(issued(3))
    await listButton(3).trigger('click')
    await flushPromises()
    expect(api.replacePlaceCode).toHaveBeenCalledWith(1, 3)
    expect(row()).toBeNull()
  })

  it('holds the yes back while another change of the places is under way', async () => {
    await mounted()
    await listButton(2).trigger('click')
    api.addPlaces.mockReturnValueOnce(new Promise(() => {}))
    const makeCodes = wrapper!.findAll('button').find((b) => b.text() === 'Generate codes')!
    await makeCodes.trigger('click')
    expect(rowButtons()[0]!.disabled).toBe(true)
  })

  it('the delete dialog takes the row away, and the list asks nothing behind it', async () => {
    await mounted()
    await listButton(2).trigger('click')
    expect(row()).not.toBeNull()
    const impact = deferred<{ data: { impact: object } }>()
    api.deletionImpact.mockReturnValueOnce(impact.promise)
    await wrapper!.find('.danger-zone button.danger').trigger('click')
    expect(row()).toBeNull()
    await listButton(1).trigger('click')         // while the impact is read
    expect(row()).not.toBeNull()
    impact.resolve({ data: { impact: { places: 3, course_works: 0, course_custom_prompts: 0 } } })
    await flushPromises()
    expect(document.body.querySelector('.modal')).not.toBeNull()
    expect(row()).toBeNull()
    await listButton(1).trigger('click')         // behind the open dialog
    await listButton(3).trigger('click')
    await flushPromises()
    expect(row()).toBeNull()
    expect(api.replacePlaceCode).not.toHaveBeenCalled()
  })
})

describe('CourseEditor: the codes of the places', () => {
  const rows = () => wrapper!.findAll('ul.place-rows li')
  const button = (label: string) => wrapper!.findAll('button').find((b) => b.text() === label)

  it('shows every code in the row of its place, and no box of codes shown once', async () => {
    await mounted()
    expect(rows()[0]!.find('code').text()).toBe('ACDEF')
    expect(rows()[1]!.find('code').text()).toBe('GHJKM')
    expect(rows()[2]!.find('code').exists()).toBe(false)
    expect(wrapper!.text()).not.toContain('shown only once')
    expect(wrapper!.find('.revealed').exists()).toBe(false)
  })

  it('"Copy" takes one line per place that has a code', async () => {
    const writeText = vi.fn().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText } })
    Object.defineProperty(window, 'isSecureContext', { configurable: true, value: true })
    await mounted()
    await button('Copy')!.trigger('click')
    await flushPromises()
    expect(writeText).toHaveBeenCalledWith('Place 1: ACDEF\nPlace 2: GHJKM')
    expect(button('Copied')).toBeDefined()
  })

  it('"Fullscreen" shows every code of the course on the board', async () => {
    await mounted()
    await button('Fullscreen')!.trigger('click')
    await flushPromises()
    const codes = [...document.body.querySelectorAll('.board-code')].map((c) => c.textContent)
    expect(codes).toEqual(['ACDEF', 'GHJKM'])
  })

  it('says of a place whose code the server holds as a checksum alone', async () => {
    const c = course()
    c.places[1] = { number: 2, code: null, has_code: true, code_issued_at: issuedAt }
    api.get.mockResolvedValue({ data: { course: c } })
    await mounted()
    expect(rows()[1]!.text()).toContain('The platform stores only a checksum of this code.')
    expect(rows()[1]!.find('code').exists()).toBe(false)
    expect(rows()[1]!.find('button').text()).toBe('Replace code')
  })

  it('a course without a readable code offers no "Copy", "Print" or "Fullscreen"', async () => {
    const c = course()
    c.places = [{ number: 3, code: null, has_code: false, code_issued_at: null }]
    api.get.mockResolvedValue({ data: { course: c } })
    await mounted()
    for (const label of ['Copy', 'Print', 'Fullscreen']) expect(button(label)).toBeUndefined()
    expect(button('Replace all codes')).toBeDefined()
  })

  it('after "Replace all codes" the rows show the codes the course page reads anew', async () => {
    await mounted()
    const c = course()
    c.places[0] = { number: 1, code: 'PQRTU', has_code: true, code_issued_at: issuedAt }
    c.places[1] = { number: 2, code: 'VWXY3', has_code: true, code_issued_at: issuedAt }
    api.get.mockResolvedValue({ data: { course: c } })
    api.replaceAllCodes.mockResolvedValueOnce({ data: { places: c.places, course: bare() } })
    await button('Replace all codes')!.trigger('click')
    rowButtons()[0]!.click()
    await flushPromises()
    expect(api.replaceAllCodes).toHaveBeenCalledWith(1)
    expect(rows()[0]!.find('code').text()).toBe('PQRTU')
    expect(rows()[1]!.find('code').text()).toBe('VWXY3')
  })

  it('after "Replace all codes" the rows show the new codes when the course cannot be read again', async () => {
    await mounted()
    api.get.mockRejectedValue(new Error('Network Error'))
    api.replaceAllCodes.mockResolvedValueOnce({ data: { course: bare(), places: [
      { number: 1, code: 'PQRTU', has_code: true, code_issued_at: issuedAt },
      { number: 2, code: 'VWXY3', has_code: true, code_issued_at: issuedAt },
      { number: 3, code: 'CDEFG', has_code: true, code_issued_at: issuedAt },
    ] } })
    await button('Replace all codes')!.trigger('click')
    rowButtons()[0]!.click()
    await flushPromises()
    expect(rows().map((r) => r.find('code').text())).toEqual(['PQRTU', 'VWXY3', 'CDEFG'])
    expect(wrapper!.text()).not.toContain('ACDEF')
  })

  it('a replacement without an answer shows no code of the place until the course is read again', async () => {
    await mounted()
    api.get.mockRejectedValue(new Error('Network Error'))
    api.replacePlaceCode.mockRejectedValueOnce(new Error('Network Error'))
    await rows()[1]!.find('button').trigger('click')
    rowButtons()[0]!.click()
    await flushPromises()
    expect(rows()[1]!.text()).toContain('The page could not read this code. Reload the page.')
    expect(rows()[1]!.find('code').exists()).toBe(false)
    expect(wrapper!.text()).toContain('The server gave no answer.')
    const writeText = vi.fn().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText } })
    Object.defineProperty(window, 'isSecureContext', { configurable: true, value: true })
    await button('Copy')!.trigger('click')
    await flushPromises()
    expect(writeText).toHaveBeenCalledWith('Place 1: ACDEF')
  })

  it('"Replace all codes" without an answer shows no code until the course is read again', async () => {
    await mounted()
    api.get.mockRejectedValue(new Error('Network Error'))
    api.replaceAllCodes.mockRejectedValueOnce(new Error('Network Error'))
    await button('Replace all codes')!.trigger('click')
    rowButtons()[0]!.click()
    await flushPromises()
    expect(wrapper!.findAll('ul.place-rows code').length).toBe(0)
    for (const label of ['Copy', 'Print', 'Fullscreen']) expect(button(label)).toBeUndefined()
    // Once the course is read again, the rows show the codes the server holds.
    api.get.mockResolvedValue({ data: { course: course() } })
    api.addPlaces.mockResolvedValueOnce({ data: { places: [], course: bare() } })
    await button('Generate codes')!.trigger('click')
    await flushPromises()
    expect(rows()[0]!.find('code').text()).toBe('ACDEF')
  })
})
