/**
 * Where the Flow board is kept between visits (views/x2x_flow.vue).
 *
 * Since 2026-12-08 the board of a place or an account is kept on the server
 * (`/api/flow/board`,
 * devserver/my_app/services/flow_board_store.py) and comes back on every device
 * the place enters with its code, the next day as well. A session without an
 * account keeps its board in the tab (sessionStorage), as every board did
 * before.
 *
 * The page hands over its functions: `snapshot` gives the board as it is kept,
 * `apply` puts a kept board on the page, `reset` puts a kept board or, for
 * null, an empty board on the page in place of the one standing there. `load`
 * reads the board once, when the page comes up; `ready` says the board stands
 * on the page, and from then on `changed` is called on every change, and the
 * board goes to the server 600 ms after the last one, at once when the page is
 * hidden or goes away. A save that does not come through is sent again; so is
 * the first reading, and where the server keeps a board by then, it takes the
 * place of what the page shows.
 *
 * CONFLICTS. A save names the revision it was made on: where another window of
 * the same place or account saved in between, the server answers 409, and this
 * window takes the board as it stands there. A window that comes to the front
 * again, unchanged since its last save, asks whether the board has moved on
 * elsewhere and takes it if it has. A window does not conflict with its own
 * saves: each names the window and its count, and a page that goes away while
 * a save is under way sends its last state beside it at once; the server keeps
 * the later of the two, whichever arrives first.
 *
 * OWNER. Every answer names the owner the board is kept for (a token, opaque
 * here), and every save names the owner of the board it was made on. A change
 * of course in the header, or a sign-in in another tab of the browser, changes
 * the session under the page: the server refuses a save for another owner (409
 * `moved`), and the page takes that owner's board, or an empty board where it
 * keeps none. A change of course in this tab is followed at once, and before it
 * and before a sign-out the page sends what is still out
 * (stores/labAuth.ts, `beforeSessionChange`).
 *
 * LEVEL. A board kept at a less strict level than the session's is held back
 * (`held`): the page starts empty and says so with its saves, and the server
 * then keeps its board at the session's level.
 *
 * REMOVED. A board the server no longer keeps (deleted by the retention sweep
 * when its 24 hours are up) leaves the page as well: kept again, it would
 * outlive its own deletion.
 *
 * TAB. Only a session without an account keeps its board in the tab, with
 * what a tab kept before 2026-12-08 (`legacy`). A page with an account reads
 * nothing from the tab and clears it, so a device that enters with another code
 * does not find the board of the place before it; a session that ends under
 * the page writes nothing there.
 */
import { onBeforeUnmount, onMounted, watch } from 'vue'
import { apiBase, holdCsrfToken } from '@/services/labApi'
import { beforeSessionChange, useLabAuthStore } from '@/stores/labAuth'
import { randomId } from '@/lib/randomId'

const TAB_KEY = 't2i_board'
const SAVE_AFTER_MS = 600
// What a request with `keepalive` may carry, in bytes; a larger board is sent
// without it when the page goes away, and a browser that ends the page first
// drops it.
const KEEPALIVE_MAX = 60_000
// A save or a first reading that did not come through is asked again after
// these waits, the last one repeated.
const RETRY_MS = [2_000, 5_000, 10_000, 30_000]

/**
 * pending: before the first reading. server: kept there. tab: a session
 * without an account. offline: the first reading failed and is asked again.
 * ended: the session ended under the page, or its owner was deleted; nothing
 * more is kept from it.
 */
type Mode = 'pending' | 'server' | 'tab' | 'offline' | 'ended'

interface Answer<T> {
  board?: T | null
  revision?: number
  owner?: string
  held?: boolean
  error?: string
}

export function useFlowBoardStore<T extends object>(opts: {
  snapshot: () => T
  apply: (board: T) => unknown
  reset: (board: T | null) => unknown
  /** The board as a tab kept it before 2026-12-08, or null; and its removal. */
  legacy: () => T | null
  clearLegacy: () => void
}) {
  const url = () => `${apiBase()}/api/flow/board`
  const auth = useLabAuthStore()
  let mode: Mode = 'pending'
  let revision = 0
  let owner = ''
  // The page was given nothing of the board kept now: it stays back at the
  // session's level.
  let held = false
  let lastSent = ''
  let timer: ReturnType<typeof setTimeout> | null = null
  let failures = 0
  const windowId = randomId()
  let seq = 0
  const flying = new Set<Promise<void>>()
  let again = false
  let adopting = false
  // Nothing is kept before the board stands on the page: a board half laid
  // would replace the whole one.
  let live = false
  let disposed = false
  let release: (() => void) | null = null

  function readTab(): T | null {
    try {
      const raw = sessionStorage.getItem(TAB_KEY)
      return raw ? (JSON.parse(raw) as T) : null
    } catch {
      return null
    }
  }

  function writeTab(body: string) {
    try {
      sessionStorage.setItem(TAB_KEY, body)
    } catch {
      /* quota: the board stays live, it just will not survive a reload */
    }
  }

  function forgetTab() {
    try {
      sessionStorage.removeItem(TAB_KEY)
      opts.clearLegacy()
    } catch {
      /* nothing kept */
    }
  }

  /**
   * The revision the server names. A save's answer only moves it on: the
   * answers of two saves of this window may come back in either order.
   */
  function takeRevision(answer: unknown, onlyForward = false) {
    const r = (answer as { revision?: unknown } | null)?.revision
    if (typeof r !== 'number' || !Number.isInteger(r) || r < 0) return
    if (!onlyForward || r > revision) revision = r
  }

  /** The owner, the revision and the holding back an answer names. */
  function takeOwner(data: Answer<T>) {
    owner = typeof data.owner === 'string' ? data.owner : ''
    held = data.held === true
    revision = 0
    takeRevision(data)
  }

  async function read(): Promise<{ status: number; data: Answer<T> | null }> {
    const answer = await fetch(url(), { credentials: 'include' })
    if (!answer.ok) return { status: answer.status, data: null }
    return { status: answer.status, data: (await answer.json()) as Answer<T> }
  }

  function wait(fn: () => void, ms: number) {
    if (disposed) return
    if (timer) clearTimeout(timer)
    timer = setTimeout(() => {
      timer = null
      fn()
    }, ms)
  }

  function retryLater(fn: () => void) {
    wait(fn, RETRY_MS[Math.min(failures, RETRY_MS.length - 1)]!)
    failures += 1
  }

  function stop(why: string) {
    console.error(`[FLOW-BOARD] ${why}; the board is no longer kept from this page`)
    mode = 'ended'
    if (timer) {
      clearTimeout(timer)
      timer = null
    }
  }

  /** The board kept for this page, or null for an empty board. */
  async function load(): Promise<T | null> {
    try {
      const { status, data } = await read()
      if (status === 401) {
        mode = 'tab'
        return readTab() ?? opts.legacy()
      }
      if (!data) throw new Error(`HTTP ${status}`)
      forgetTab()
      takeOwner(data)
      // A save carries the session's token, and the last one, sent as the
      // page closes, leaves only where the token is held already.
      holdCsrfToken()
      mode = 'server'
      return data.board ?? null
    } catch (e) {
      console.error('[FLOW-BOARD] the kept board could not be read; asked again shortly:', e)
      mode = 'offline'
      return null
    }
  }

  /** The board stands on the page: from here on every change is kept. */
  function ready() {
    if (disposed) return
    live = true
    const body = JSON.stringify(opts.snapshot())
    if (mode === 'server') lastSent = body
    else if (mode === 'tab') writeTab(body)
    else if (mode === 'offline') retryLater(() => void recover())
  }

  /** The first reading, asked again: a board kept by then takes the page. */
  async function recover() {
    if (disposed || mode !== 'offline') return
    try {
      const { status, data } = await read()
      if (disposed) return
      if (status === 401) {
        mode = 'tab'
        writeTab(JSON.stringify(opts.snapshot()))
        return
      }
      if (!data) throw new Error(`HTTP ${status}`)
      forgetTab()
      takeOwner(data)
      holdCsrfToken()
      mode = 'server'
      failures = 0
      if (data.board) {
        await take(data.board, true)
      } else {
        lastSent = ''
        schedule()
      }
    } catch (e) {
      console.error('[FLOW-BOARD] the kept board could not be read; asked again:', e)
      retryLater(() => void recover())
    }
  }

  function schedule() {
    wait(() => void save(false), SAVE_AFTER_MS)
  }

  function changed() {
    if (!live || adopting) return
    if (mode === 'server') schedule()
    else if (mode === 'tab') writeTab(JSON.stringify(opts.snapshot()))
  }

  function save(leaving: boolean) {
    // While a kept board is being laid, the page holds half of it.
    if (!live || mode !== 'server' || adopting) return
    const body = JSON.stringify(opts.snapshot())
    if (body === lastSent) return
    // A save under way is cut off when the page goes away; the last state
    // goes out beside it at once.
    if (flying.size && !leaving) {
      again = true
      return
    }
    const sent = send(body, leaving)
    flying.add(sent)
    void sent.finally(() => flying.delete(sent))
  }

  async function send(body: string, leaving: boolean) {
    seq += 1
    const payload =
      `{"revision":${revision},"owner":${JSON.stringify(owner)},"window":"${windowId}",` +
      `"seq":${seq}${held ? ',"held":true' : ''},"board":${body}}`
    let retry = false
    try {
      const answer = await fetch(url(), {
        method: 'PUT',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: payload,
        keepalive: leaving && new TextEncoder().encode(payload).length < KEEPALIVE_MAX,
      })
      if (answer.ok) {
        takeRevision(await answer.json(), true)
        lastSent = body
        held = false
        failures = 0
      } else if (answer.status === 409) {
        const why = (await answer.json().catch(() => null)) as Answer<T> | null
        // A later save of this window is kept already: nothing to take.
        if (why?.error === 'superseded') takeRevision(why, true)
        // A page that is gone takes nothing, and its last state, made on a
        // board that moved on, is not sent on the revision of the other.
        else if (disposed) again = false
        else await adopt()
      } else if (answer.status === 401) {
        stop('the session ended')
      } else if (answer.status === 410) {
        stop('the place, the account or the course was deleted')
      } else {
        console.error(`[FLOW-BOARD] the board was not kept (${answer.status})`)
        retry = answer.status >= 500
      }
    } catch (e) {
      console.error('[FLOW-BOARD] the board was not kept:', e)
      retry = true
    } finally {
      // This request is still counted until its own promise has settled.
      const othersOut = flying.size > 1
      if (again && !othersOut) {
        again = false
        // A change made while the last save was under way, the page already
        // gone: sent now, there is no later.
        if (disposed) setTimeout(() => save(false))
        else schedule()
      } else if (retry && !disposed && !timer && mode === 'server') {
        retryLater(() => save(false))
      }
    }
  }

  /** Lay a kept board, or an empty one, on the page. */
  async function take(board: T | null, replace = false) {
    if (timer) {
      clearTimeout(timer)
      timer = null
    }
    adopting = true
    try {
      if (replace) await opts.reset(board)
      else if (board) await opts.apply(board)
    } finally {
      adopting = false
    }
    lastSent = JSON.stringify(opts.snapshot())
  }

  /** Take the board as the server keeps it now. */
  async function adopt(onlyIfNewer = false) {
    if (disposed) return
    try {
      const { status, data } = await read()
      if (disposed) return
      if (status === 401) {
        stop('the session ended')
        return
      }
      if (!data) return
      if (data.owner !== owner) {
        // Another owner under the page: its board, or an empty one.
        takeOwner(data)
        await take(data.board ?? null, true)
        return
      }
      if (onlyIfNewer) {
        if (!(typeof data.revision === 'number' && data.revision > revision)) return
        // Changed here since the last save: that save meets the other
        // window's at the server.
        if (timer || flying.size || JSON.stringify(opts.snapshot()) !== lastSent) return
      }
      if (!data.board && data.revision === 0 && revision > 0) {
        // Removed on the server: it leaves the page as well.
        takeOwner(data)
        await take(null, true)
        return
      }
      takeRevision(data)
      // A board held back here leaves the page as it stands, and `held` as it
      // was: what the page shows may have been given to it at a looser level,
      // before the level was tightened.
      if (data.board) {
        held = false
        await take(data.board)
      }
    } catch (e) {
      console.error('[FLOW-BOARD] the board kept elsewhere could not be read:', e)
    }
  }

  function flush(leaving: boolean) {
    if (timer) {
      clearTimeout(timer)
      timer = null
    }
    save(leaving)
  }

  /** What is still out, sent and answered before the session changes. */
  async function sendNow() {
    if (!live || mode !== 'server') return
    while (flying.size) await Promise.allSettled([...flying])
    if (timer) {
      clearTimeout(timer)
      timer = null
    }
    again = false
    save(false)
    while (flying.size) await Promise.allSettled([...flying])
  }

  function onVisibility() {
    if (document.visibilityState === 'hidden') {
      flush(true)
      return
    }
    if (!live || mode !== 'server' || timer || flying.size) return
    void adopt(true)
  }
  const onPageHide = () => flush(true)

  // A change of course in the header of this tab: the page follows it at once.
  watch(
    () => [auth.user?.id ?? null, auth.activeCourseId ?? null],
    () => {
      if (live && !disposed && mode === 'server') void adopt()
    }
  )

  onMounted(() => {
    document.addEventListener('visibilitychange', onVisibility)
    window.addEventListener('pagehide', onPageHide)
    release = beforeSessionChange(sendNow)
  })
  onBeforeUnmount(() => {
    document.removeEventListener('visibilitychange', onVisibility)
    window.removeEventListener('pagehide', onPageHide)
    release?.()
    flush(false)
    disposed = true
  })

  return { load, ready, changed }
}
