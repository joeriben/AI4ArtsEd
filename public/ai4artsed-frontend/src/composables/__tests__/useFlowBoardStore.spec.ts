/**
 * The Flow board kept per place or account (composables/useFlowBoardStore.ts),
 * against a server that answers as routes/flow_board_routes.py does.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import * as labAuth from '@/stores/labAuth'
import { useFlowBoardStore } from '../useFlowBoardStore'

vi.mock('@/services/labApi', async (actual) => ({
  ...(await actual<typeof import('@/services/labApi')>()),
  apiBase: () => '',
  holdCsrfToken: () => {},
}))

vi.mock('@/stores/labAuth', async () => {
  const { reactive } = await import('vue')
  const auth = reactive({ user: { id: 2 } as { id: number } | null, activeCourseId: 3 as number | null })
  const before = { send: null as null | (() => Promise<unknown>) }
  return {
    useLabAuthStore: () => auth,
    beforeSessionChange: (send: () => Promise<unknown>) => {
      before.send = send
      return () => {
        before.send = null
      }
    },
    __auth: auth,
    __before: before,
  }
})

const auth = (labAuth as unknown as { __auth: { user: { id: number } | null; activeCourseId: number | null } }).__auth
const before = (labAuth as unknown as { __before: { send: null | (() => Promise<unknown>) } }).__before

type Board = { n: number }

/** The server: one owner's board at a time, as the route answers for it. */
const srv = {
  owner: 'a',
  board: null as Board | null,
  revision: 0,
  held: false,
  noAccount: false,
  failGets: 0,
  putStatus: null as null | number,
  gate: null as null | Promise<void>,
  puts: [] as Array<Record<string, unknown>>,
}

function res(status: number, body: unknown): Response {
  return { ok: status >= 200 && status < 300, status, json: () => Promise.resolve(body) } as unknown as Response
}

async function answer(url: unknown, init?: RequestInit): Promise<Response> {
  if (!String(url).includes('/api/flow/board')) return res(200, {})
  if (srv.noAccount) return res(401, { error: 'no_owner' })
  if (init?.method === 'PUT') {
    const body = JSON.parse(String(init.body)) as Record<string, unknown>
    srv.puts.push(body)
    if (srv.gate) await srv.gate
    if (srv.putStatus !== null) return res(srv.putStatus, { error: 'refused' })
    if (body.owner !== srv.owner) return res(409, { error: 'moved' })
    if (body.revision !== srv.revision) return res(409, { error: 'stale', revision: srv.revision })
    srv.board = body.board as Board
    srv.revision += 1
    srv.held = false
    return res(200, { revision: srv.revision, owner: srv.owner })
  }
  if (srv.failGets > 0) {
    srv.failGets -= 1
    return res(503, {})
  }
  return res(200, { board: srv.held ? null : srv.board, revision: srv.revision, owner: srv.owner, held: srv.held })
}

let w: VueWrapper | null = null

function page() {
  const shown = { board: { n: 0 } as Board }
  const apply = vi.fn(async (b: Board) => {
    shown.board = b
  })
  const reset = vi.fn(async (b: Board | null) => {
    shown.board = b ?? { n: 0 }
  })
  let api!: ReturnType<typeof useFlowBoardStore<Board>>
  w = mount(
    defineComponent({
      setup() {
        api = useFlowBoardStore<Board>({
          snapshot: () => ({ ...shown.board }),
          apply,
          reset,
          legacy: () => null,
          clearLegacy: () => {},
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
  const open = async () => {
    const board = await api.load()
    if (board) shown.board = board
    api.ready()
  }
  return { shown, apply, reset, api: () => api, change, open }
}

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
  Object.assign(srv, {
    owner: 'a', board: null, revision: 0, held: false, noAccount: false,
    failGets: 0, putStatus: null, gate: null, puts: [],
  })
  auth.user = { id: 2 }
  auth.activeCourseId = 3
  sessionStorage.clear()
  vi.stubGlobal('fetch', vi.fn(answer))
})

afterEach(() => {
  w?.unmount()
  w = null
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

describe('the tab', () => {
  it('is neither read nor kept where the session has an account', async () => {
    sessionStorage.setItem('t2i_board', JSON.stringify({ n: 99 }))
    const p = page()
    expect(await p.api().load()).toBeNull()
    expect(sessionStorage.getItem('t2i_board')).toBeNull()
  })

  it('keeps the board of a session without an account', async () => {
    srv.noAccount = true
    sessionStorage.setItem('t2i_board', JSON.stringify({ n: 5 }))
    const p = page()
    expect(await p.api().load()).toEqual({ n: 5 })
    p.api().ready()
    p.shown.board = { n: 6 }
    p.api().changed()
    expect(JSON.parse(sessionStorage.getItem('t2i_board')!)).toEqual({ n: 6 })
  })

  it('takes nothing when the session ends under the page', async () => {
    srv.board = { n: 1 }
    srv.revision = 1
    const p = page()
    await p.open()
    srv.putStatus = 401
    await p.change(2)
    expect(sessionStorage.getItem('t2i_board')).toBeNull()
    await p.change(3)
    expect(srv.puts).toHaveLength(1)
  })
})

describe('the owner', () => {
  it('a save made for one course is refused in another, and the page takes that course’s board', async () => {
    srv.board = { n: 1 }
    srv.revision = 1
    const p = page()
    await p.open()
    await p.change(2)
    expect(srv.puts.at(-1)).toMatchObject({ owner: 'a', revision: 1, board: { n: 2 } })
    // The session moves on in another tab: course b keeps its own board.
    Object.assign(srv, { owner: 'b', board: { n: 50 }, revision: 4 })
    await p.change(3)
    expect(p.reset).toHaveBeenLastCalledWith({ n: 50 })
    expect(srv.board).toEqual({ n: 50 })
    await p.change(51)
    expect(srv.puts.at(-1)).toMatchObject({ owner: 'b', revision: 4, board: { n: 51 } })
  })

  it('follows a change of course in this tab at once, to an empty board', async () => {
    srv.board = { n: 1 }
    srv.revision = 1
    const p = page()
    await p.open()
    Object.assign(srv, { owner: 'b', board: null, revision: 0 })
    auth.activeCourseId = 9
    await flushPromises()
    expect(p.reset).toHaveBeenLastCalledWith(null)
    expect(srv.puts).toHaveLength(0)
  })

  it('sends what is still out before the session changes', async () => {
    srv.board = { n: 1 }
    srv.revision = 1
    const p = page()
    await p.open()
    p.shown.board = { n: 2 }
    p.api().changed()
    await before.send!()
    expect(srv.board).toEqual({ n: 2 })
  })
})

describe('the server’s board', () => {
  it('leaves the page where the server removed it, and is not written again', async () => {
    srv.board = { n: 1 }
    srv.revision = 1
    const p = page()
    await p.open()
    Object.assign(srv, { board: null, revision: 0 })
    await p.change(2)
    expect(p.reset).toHaveBeenLastCalledWith(null)
    expect(srv.board).toBeNull()
  })

  it('held back at the session’s level: the page starts empty and says so, once', async () => {
    Object.assign(srv, { board: { n: 1 }, revision: 1, held: true })
    const p = page()
    expect(await p.api().load()).toBeNull()
    p.api().ready()
    await p.change(2)
    expect(srv.puts.at(-1)).toMatchObject({ held: true, board: { n: 2 } })
    await p.change(3)
    expect(srv.puts.at(-1)!.held).toBeUndefined()
  })

  it('is asked again where the first reading failed, and takes the page', async () => {
    Object.assign(srv, { board: { n: 8 }, revision: 2, failGets: 1 })
    const p = page()
    await p.open()
    expect(p.shown.board).toEqual({ n: 0 })
    await vi.advanceTimersByTimeAsync(2_100)
    expect(p.reset).toHaveBeenLastCalledWith({ n: 8 })
  })
})

describe('leaving', () => {
  it('a page that goes while its save is under way does not send its state on the other window’s revision', async () => {
    srv.board = { n: 1 }
    srv.revision = 1
    const p = page()
    await p.open()
    let open!: () => void
    srv.gate = new Promise<void>((resolve) => (open = resolve))
    await p.change(2)
    // Another window of the same place saves meanwhile.
    Object.assign(srv, { board: { n: 77 }, revision: 2 })
    p.shown.board = { n: 3 }
    w!.unmount()
    w = null
    srv.gate = null
    open()
    await vi.advanceTimersByTimeAsync(10)
    expect(srv.board).toEqual({ n: 77 })
    expect(srv.puts).toHaveLength(1)
  })

  it('a save that does not come through is sent again', async () => {
    srv.board = { n: 1 }
    srv.revision = 1
    const p = page()
    await p.open()
    srv.putStatus = 503
    await p.change(2)
    srv.putStatus = null
    await vi.advanceTimersByTimeAsync(2_100)
    expect(srv.board).toEqual({ n: 2 })
  })
})
