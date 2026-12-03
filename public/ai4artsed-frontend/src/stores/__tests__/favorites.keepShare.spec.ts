/**
 * Keeping and sharing (stores/favorites.ts). The star keeps a run in the
 * keeper's own list ("Mine"); sharing hands it to the course ("All"). A run
 * kept without saying so is kept privately, and the share button keeps and
 * shares a run not yet kept in one press.
 */
import { describe, it, expect, beforeEach, vi, type Mock } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'

vi.mock('axios', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
    isAxiosError: (e: unknown) => !!(e as { isAxiosError?: boolean } | null)?.isAxiosError,
  },
}))

import axios from 'axios'
import { useFavoritesStore, type FavoriteItem } from '../favorites'

const get = axios.get as unknown as Mock
const post = axios.post as unknown as Mock
const patch = axios.patch as unknown as Mock

const DEVICE = 'browser-1_2026-12-03'

function deferred<T>() {
  let resolve!: (value: T) => void
  let reject!: (reason: unknown) => void
  const promise = new Promise<T>((r, j) => { resolve = r; reject = j })
  return { promise, resolve, reject }
}

const entry = (runId: string, shared: boolean | undefined, mayChange = true): FavoriteItem => ({
  run_id: runId,
  added_at: '2026-12-03T10:00:00',
  thumbnail_url: `/api/media/image/${runId}/0`,
  media_type: 'image',
  user_id: 'anonymous',
  user_note: '',
  may_change: mayChange,
  shared,
})
const listing = (...items: FavoriteItem[]) =>
  ({ data: { favorites: items, total: items.length, mode: 'global' } })
const refused = (status: number, error: string) =>
  Object.assign(new Error(error), { isAxiosError: true, response: { status, data: { error } } })

beforeEach(() => {
  setActivePinia(createPinia())
  get.mockReset()
  post.mockReset()
  patch.mockReset()
})

describe('keeping', () => {
  it('keeps privately unless asked to share', async () => {
    const store = useFavoritesStore()
    post.mockResolvedValueOnce({ data: { success: true, favorite: entry('run_a', false), total: 1 } })
    expect(await store.addFavorite('run_a', 'image', DEVICE)).toBe(true)
    expect(post.mock.calls[0]![1]).toMatchObject({ run_id: 'run_a', shared: false })
    expect(store.isFavorited('run_a')).toBe(true)
    expect(store.isShared('run_a')).toBe(false)
  })

  it('carries the asked sharing on the optimistic entry and in the request', async () => {
    const store = useFavoritesStore()
    const answer = deferred<unknown>()
    post.mockReturnValueOnce(answer.promise)
    const adding = store.addFavorite('run_a', 'image', DEVICE, 'anonymous', 'mean-images', true)
    expect(store.isShared('run_a')).toBe(true)
    expect(post.mock.calls[0]![1]).toMatchObject({ shared: true, source_view: 'mean-images' })
    answer.resolve({ data: { success: true, favorite: entry('run_a', true), total: 1 } })
    expect(await adding).toBe(true)
    expect(store.isShared('run_a')).toBe(true)
  })
})

describe('isShared', () => {
  it('counts only the asker’s own shared entry', async () => {
    const store = useFavoritesStore()
    get.mockResolvedValueOnce(listing(
      entry('run_own', true),
      entry('run_private', false),
      entry('run_other', true, false),
    ))
    await store.loadFavorites(DEVICE)
    expect(store.isShared('run_own')).toBe(true)
    expect(store.isShared('run_private')).toBe(false)
    expect(store.isShared('run_other')).toBe(false)
  })
})

describe('setShared', () => {
  it('patches the run and changes the entry at once', async () => {
    const store = useFavoritesStore()
    get.mockResolvedValueOnce(listing(entry('run_a', false)))
    await store.loadFavorites(DEVICE)
    const answer = deferred<unknown>()
    patch.mockReturnValueOnce(answer.promise)
    const sharing = store.setShared('run_a', true, DEVICE)
    expect(store.isShared('run_a')).toBe(true)
    expect(patch).toHaveBeenCalledWith('/api/favorites/run_a', { shared: true, device_id: DEVICE })
    answer.resolve({ data: { success: true, run_id: 'run_a', shared: true } })
    expect(await sharing).toBe(true)
    expect(store.isShared('run_a')).toBe(true)
    expect(store.isFavorited('run_a')).toBe(true)
  })

  it('refuses a second press while the first is out', async () => {
    const store = useFavoritesStore()
    get.mockResolvedValueOnce(listing(entry('run_a', false)))
    await store.loadFavorites(DEVICE)
    const answer = deferred<unknown>()
    patch.mockReturnValueOnce(answer.promise)
    const first = store.setShared('run_a', true, DEVICE)
    expect(await store.setShared('run_a', false, DEVICE)).toBe(false)
    expect(patch).toHaveBeenCalledTimes(1)
    answer.resolve({ data: { success: true, run_id: 'run_a', shared: true } })
    expect(await first).toBe(true)
    expect(store.isShared('run_a')).toBe(true)
  })

  it('rolls back where the server refuses', async () => {
    const store = useFavoritesStore()
    get.mockResolvedValueOnce(listing(entry('run_a', false)))
    await store.loadFavorites(DEVICE)
    patch.mockRejectedValueOnce(refused(403, 'not yours'))
    expect(await store.setShared('run_a', true, DEVICE)).toBe(false)
    expect(store.isShared('run_a')).toBe(false)
    expect(store.error).toBe('not yours')
  })

  it('takes an unshared run out of "All" and puts it back on refusal', async () => {
    const store = useFavoritesStore()
    store.viewMode = 'global'
    get.mockResolvedValueOnce(listing(entry('run_a', true), entry('run_b', true, false)))
    await store.loadFavorites(DEVICE)
    const answer = deferred<unknown>()
    patch.mockReturnValueOnce(answer.promise)
    const unsharing = store.setShared('run_a', false, DEVICE)
    expect(store.favorites.map((f) => f.run_id)).toEqual(['run_b'])
    answer.reject(refused(500, 'boom'))
    expect(await unsharing).toBe(false)
    expect(store.favorites.map((f) => f.run_id)).toEqual(['run_a', 'run_b'])
    expect(store.isShared('run_a')).toBe(true)
  })

  it('does nothing for a run the asker does not keep', async () => {
    const store = useFavoritesStore()
    get.mockResolvedValueOnce(listing(entry('run_other', true, false)))
    await store.loadFavorites(DEVICE)
    expect(await store.setShared('run_other', false, DEVICE)).toBe(false)
    expect(patch).not.toHaveBeenCalled()
  })
})

describe('toggleShare', () => {
  it('keeps and shares a run not yet kept in one press', async () => {
    const store = useFavoritesStore()
    post.mockResolvedValueOnce({ data: { success: true, favorite: entry('run_a', true), total: 1 } })
    expect(await store.toggleShare('run_a', 'image', DEVICE, 'anonymous', 'mean-images')).toBe(true)
    expect(post.mock.calls[0]![1]).toMatchObject({ run_id: 'run_a', shared: true })
    expect(patch).not.toHaveBeenCalled()
    expect(store.isFavorited('run_a')).toBe(true)
    expect(store.isShared('run_a')).toBe(true)
  })

  it('switches a kept run between shared and private', async () => {
    const store = useFavoritesStore()
    get.mockResolvedValueOnce(listing(entry('run_a', false)))
    await store.loadFavorites(DEVICE)
    patch.mockResolvedValueOnce({ data: { success: true, run_id: 'run_a', shared: true } })
    expect(await store.toggleShare('run_a', 'image', DEVICE)).toBe(true)
    expect(patch.mock.calls[0]![1]).toEqual({ shared: true, device_id: DEVICE })
    patch.mockResolvedValueOnce({ data: { success: true, run_id: 'run_a', shared: false } })
    expect(await store.toggleShare('run_a', 'image', DEVICE)).toBe(true)
    expect(patch.mock.calls[1]![1]).toEqual({ shared: false, device_id: DEVICE })
    expect(store.isShared('run_a')).toBe(false)
    expect(store.isFavorited('run_a')).toBe(true)
    expect(post).not.toHaveBeenCalled()
  })
  it('keeps private stars lit in "All" view and promotes to "All" when shared', async () => {
    const store = useFavoritesStore()
    store.viewMode = 'global'
    get.mockResolvedValueOnce({
      data: {
        favorites: [entry('run_shared', true, false)],
        own_run_ids: ['run_private'],
        total: 1,
        mode: 'global',
      },
    })
    await store.loadFavorites(DEVICE)
    expect(store.favorites.map((f) => f.run_id)).toEqual(['run_shared'])
    expect(store.isFavorited('run_private')).toBe(true)
    expect(store.isShared('run_private')).toBe(false)

    // Keeping another private run while "All" is open lights its star without entering the "All" strip.
    post.mockResolvedValueOnce({ data: { success: true, favorite: entry('run_priv2', false), total: 2 } })
    expect(await store.addFavorite('run_priv2', 'image', DEVICE)).toBe(true)
    expect(store.isFavorited('run_priv2')).toBe(true)
    expect(store.favorites.map((f) => f.run_id)).toEqual(['run_shared'])

    // Sharing `run_private` while "All" is open patches and reloads it into "All".
    patch.mockResolvedValueOnce({ data: { success: true, run_id: 'run_private', shared: true } })
    get.mockResolvedValueOnce({
      data: {
        favorites: [entry('run_private', true, true), entry('run_shared', true, false)],
        own_run_ids: ['run_private', 'run_priv2'],
        total: 2,
        mode: 'global',
      },
    })
    expect(await store.toggleShare('run_private', 'image', DEVICE)).toBe(true)
    expect(store.favorites.map((f) => f.run_id)).toEqual(['run_private', 'run_shared'])
    expect(store.isShared('run_private')).toBe(true)
  })
})
