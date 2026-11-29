/**
 * The number of date requests on the gear (stores/dateRequests.ts,
 * 2026-11-22): asked for when an admin's sign-in begins and every minute,
 * set by every listing of the tab "Scheduling", kept where a reading fails.
 */
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'

const { api } = vi.hoisted(() => ({ api: { count: vi.fn() } }))
vi.mock('@/services/labApi', () => ({ adminCourseDatesApi: api }))

import { useDateRequestsStore, DATE_REQUESTS_EVERY_MS } from '../dateRequests'

const flush = () => new Promise((resolve) => setTimeout(resolve, 0))

beforeEach(() => {
  setActivePinia(createPinia())
  api.count.mockReset()
  api.count.mockResolvedValue({ data: { requests: 2 } })
})

afterEach(() => {
  vi.useRealTimers()
})

describe('dateRequests', () => {
  it('asks when it starts and every minute after', async () => {
    vi.useFakeTimers()
    const store = useDateRequestsStore()
    store.start()
    await vi.advanceTimersByTimeAsync(0)
    expect(api.count).toHaveBeenCalledTimes(1)
    expect(store.count).toBe(2)
    api.count.mockResolvedValue({ data: { requests: 3 } })
    await vi.advanceTimersByTimeAsync(DATE_REQUESTS_EVERY_MS)
    expect(api.count).toHaveBeenCalledTimes(2)
    expect(store.count).toBe(3)
    store.start()
    await vi.advanceTimersByTimeAsync(0)
    expect(api.count).toHaveBeenCalledTimes(2)
    store.stop()
  })

  it('stops asking and shows no number once the sign-in is no admin\'s', async () => {
    vi.useFakeTimers()
    const store = useDateRequestsStore()
    store.start()
    await vi.advanceTimersByTimeAsync(0)
    store.stop()
    expect(store.count).toBe(0)
    await vi.advanceTimersByTimeAsync(3 * DATE_REQUESTS_EVERY_MS)
    expect(api.count).toHaveBeenCalledTimes(1)
    expect(store.count).toBe(0)
  })

  it('keeps the number last read where a reading fails', async () => {
    const store = useDateRequestsStore()
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {})
    store.start()
    await flush()
    api.count.mockRejectedValueOnce(new Error('Network Error'))
    await store.refresh()
    expect(store.count).toBe(2)
    expect(warn).toHaveBeenCalled()
    warn.mockRestore()
    store.stop()
  })

  it('drops an answer asked for before the tab set the number', async () => {
    let answer: (v: { data: { requests: number } }) => void = () => {}
    const store = useDateRequestsStore()
    store.start()
    await flush()
    api.count.mockReturnValueOnce(new Promise((resolve) => { answer = resolve }))
    const asked = store.refresh()
    store.set(0)
    answer({ data: { requests: 5 } })
    await asked
    expect(store.count).toBe(0)
    store.stop()
  })
})
