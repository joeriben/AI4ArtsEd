/**
 * A board kept at a path that changes under the page (composables/useKeptBoard.ts),
 * as the stage of a Together conversation is (views/resona.vue), against a
 * server that answers as the stage route in routes/resona_routes.py does.
 * The protocol it shares with Flow is covered in useFlowBoardStore.spec.ts.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { mount, type VueWrapper } from '@vue/test-utils'
import { useKeptBoard } from '../useKeptBoard'

vi.mock('@/services/labApi', async (actual) => ({
  ...(await actual<typeof import('@/services/labApi')>()),
  apiBase: () => '',
  holdCsrfToken: () => {},
}))

vi.mock('@/stores/labAuth', async () => {
  const { reactive } = await import('vue')
  const auth = reactive({ user: { id: 2 } as { id: number } | null, activeCourseId: 3 as number | null })
  return {
    useLabAuthStore: () => auth,
    beforeSessionChange: () => () => {},
  }
})

type Board = { n: number }

interface Kept {
  board: Board | null
  revision: number
}

/** The server: one board per conversation, refused where the conversation is gone. */
const srv = {
  boards: new Map<string, Kept>(),
  gone: new Set<string>(),
  noAccount: false,
  gate: null as null | Promise<void>,
  puts: [] as Array<{ path: string; body: Record<string, unknown> }>,
}

function res(status: number, body: unknown): Response {
  return { ok: status >= 200 && status < 300, status, json: () => Promise.resolve(body) } as unknown as Response
}

async function answer(url: unknown, init?: RequestInit): Promise<Response> {
  const path = String(url)
  if (!path.startsWith('/stage/')) return res(200, {})
  if (init?.method === 'PUT') srv.puts.push({ path, body: JSON.parse(String(init.body)) })
  if (srv.noAccount) return res(401, { error: 'no_owner' })
  if (srv.gone.has(path)) return res(410, { error: 'gone' })
  const kept = srv.boards.get(path) ?? { board: null, revision: 0 }
  if (init?.method === 'PUT') {
    const body = JSON.parse(String(init.body)) as Record<string, unknown>
    if (srv.gate) await srv.gate
    if (body.owner !== path) return res(409, { error: 'moved' })
    if (body.revision !== kept.revision) return res(409, { error: 'stale', revision: kept.revision })
    srv.boards.set(path, { board: body.board as Board, revision: kept.revision + 1 })
    return res(200, { revision: kept.revision + 1, owner: path })
  }
  return res(200, { board: kept.board, revision: kept.revision, owner: path, held: false })
}

let w: VueWrapper | null = null

function page() {
  const shown = { board: { n: 0 } as Board, path: null as string | null, paused: false }
  const kept = vi.fn()
  let api!: ReturnType<typeof useKeptBoard<Board>>
  w = mount(
    defineComponent({
      setup() {
        api = useKeptBoard<Board>({
          label: 'TEST-BOARD',
          path: () => shown.path,
          snapshot: () => ({ ...shown.board }),
          apply: (b) => {
            shown.board = b
          },
          reset: (b) => {
            shown.board = b ?? { n: 0 }
          },
          paused: () => shown.paused,
          onKept: kept,
        })
        return () => h('div')
      },
    })
  )
  const change = async (n: number) => {
    shown.board = { n }
    api.changed()
    await vi.advanceTimersByTimeAsync(700)
  }
  /** Open another conversation: the page clears, the store follows. */
  const open = async (path: string | null, dirty = false) => {
    api.detach()
    shown.path = path
    if (!dirty) shown.board = { n: 0 }
    const board = await api.follow()
    if (board) shown.board = board
    api.ready({ dirty })
    await vi.advanceTimersByTimeAsync(700)
  }
  return { shown, kept, api: () => api, change, open }
}

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
  Object.assign(srv, { boards: new Map(), gone: new Set(), noAccount: false, gate: null, puts: [] })
  vi.stubGlobal('fetch', vi.fn(answer))
})

afterEach(() => {
  w?.unmount()
  w = null
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

describe('the path', () => {
  it('keeps nothing while there is none, and keeps the board once there is one', async () => {
    const p = page()
    await p.open(null)
    await p.change(1)
    expect(srv.puts).toHaveLength(0)
    await p.open('/stage/a')
    await p.change(2)
    expect(srv.puts.map((x) => x.path)).toEqual(['/stage/a'])
    expect(srv.boards.get('/stage/a')?.board).toEqual({ n: 2 })
    expect(p.kept).toHaveBeenCalledWith(1, '{"n":2}')
  })

  it('follows another conversation: each keeps its own board', async () => {
    srv.boards.set('/stage/b', { board: { n: 7 }, revision: 4 })
    const p = page()
    await p.open('/stage/a')
    await p.change(1)
    await p.open('/stage/b')
    expect(p.shown.board).toEqual({ n: 7 })
    expect(p.api().revision()).toBe(4)
    await p.change(8)
    expect(srv.boards.get('/stage/a')?.board).toEqual({ n: 1 })
    expect(srv.boards.get('/stage/b')).toEqual({ board: { n: 8 }, revision: 5 })
  })

  it('takes no answer about the board before for the board now', async () => {
    const p = page()
    await p.open('/stage/a')
    let release!: () => void
    srv.gate = new Promise<void>((r) => (release = r))
    p.shown.board = { n: 1 }
    p.api().changed()
    await vi.advanceTimersByTimeAsync(700)
    expect(srv.puts).toHaveLength(1)
    srv.gate = null
    await p.open('/stage/b')
    release()
    await vi.advanceTimersByTimeAsync(0)
    // The save for a was kept there, and nothing of it reaches b.
    expect(srv.boards.get('/stage/a')?.board).toEqual({ n: 1 })
    expect(p.kept).not.toHaveBeenCalled()
    expect(p.api().revision()).toBe(0)
    await p.change(3)
    expect(srv.boards.get('/stage/b')).toEqual({ board: { n: 3 }, revision: 1 })
  })

  it('sends what stands on the page where it came from elsewhere (dirty)', async () => {
    const p = page()
    p.shown.board = { n: 5 }
    await p.open('/stage/a', true)
    expect(srv.boards.get('/stage/a')?.board).toEqual({ n: 5 })
  })
})

describe('refusals', () => {
  it('keeps nothing more where the conversation was deleted', async () => {
    const p = page()
    await p.open('/stage/a')
    await p.change(1)
    srv.gone.add('/stage/a')
    await p.change(2)
    await p.change(3)
    expect(srv.puts).toHaveLength(2)
  })

  it('a conversation that is gone when it is opened is not kept from the page', async () => {
    srv.gone.add('/stage/a')
    const p = page()
    await p.open('/stage/a')
    await p.change(1)
    expect(srv.puts).toHaveLength(0)
  })

  it('without an account nothing is kept, and nothing goes to the tab', async () => {
    srv.noAccount = true
    sessionStorage.clear()
    const p = page()
    await p.open('/stage/a')
    await p.change(1)
    expect(srv.puts).toHaveLength(0)
    expect(sessionStorage.length).toBe(0)
  })
})

describe('the pause', () => {
  it('sends nothing while paused, and the board as it stands once resumed', async () => {
    const p = page()
    await p.open('/stage/a')
    p.shown.paused = true
    await p.change(1)
    await p.change(2)
    expect(srv.puts).toHaveLength(0)
    p.shown.paused = false
    p.api().changed()
    await vi.advanceTimersByTimeAsync(700)
    expect(srv.puts).toHaveLength(1)
    expect(srv.boards.get('/stage/a')?.board).toEqual({ n: 2 })
  })
})
