/**
 * THE DEVICE COPY OF THE STAGE: what the Together surface and shelves hold,
 * between a change on this device and its arrival on the server.
 *
 * Since 2026-12-08 the stage and the shelves of a conversation are kept on
 * the server with the conversation (`/api/resona/journal/<id>/board`, kept
 * from views/resona.vue through composables/useKeptBoard.ts), and every device
 * the place or the account signs in on finds them there. This copy is written
 * at once on every change and removed once the server has kept the same
 * board: a reload in between finds it here, made on the revision the server
 * still keeps, and the page sends it on. A copy made on an older revision,
 * where another device saved since, is not taken. While the journal is paused
 * the stage goes nowhere else.
 *
 * WHAT A BROWSER KEPT BEFORE (version 4). Until 2026-12-08 the stage was kept
 * here alone, under the conversation it belonged to. Such a stage is taken
 * once for that conversation, where the server keeps no stage for it yet, and
 * sent there.
 *
 * A session without an account keeps no stage on the server; its stage stays
 * here, as every stage did before.
 *
 * IT IS ALLOWED TO FAIL GRACEFULLY
 *   A private window refuses `localStorage` and a full quota throws. Nothing
 *   here raises: on quota pressure it retries once with compact entity
 *   excerpts (full library dossiers reload via `/api/resona/library/<doc_id>`)
 *   rather than wiping an existing copy.
 */

const KEY = 'resona_board'

/** Raised when the shape the view writes changes; an older copy is dropped
 *  rather than read wrong. 4 (2026-12-04): viewport-bound CSS-Grid stage
 *  without pan/zoom world coords, direct literature/scenario filing in
 *  Agent-Regal, and per-item shelf placement (`user` | `center` | `agent`).
 *  5 (2026-12-08): the same board, as the copy of what goes to the server,
 *  with the revision it was made on. */
const VERSION = 5
const BEFORE_SERVER = 4

export type BoardPayload = Record<string, unknown>

interface Envelope {
  version: number
  journalId?: string | null
  baseRevision?: number
  savedAt: number
  board: BoardPayload
}

/**
 * The copy this device holds of the stage of `journalId`: one made on the
 * revision the server keeps now (`serverRevision`), or one this browser kept
 * before 2026-12-08, where the server keeps no stage for the conversation yet.
 */
export function readStageCopy(journalId: string, serverRevision: number): BoardPayload | null {
  let raw: string | null = null
  try {
    raw = localStorage.getItem(KEY)
  } catch {
    return null
  }
  if (!raw) return null
  try {
    const env = JSON.parse(raw) as Envelope | null
    if (!env || !env.board || typeof env.board !== 'object' || Array.isArray(env.board)) return null
    if (!journalId || env.journalId !== journalId) return null
    if (env.version === VERSION) return env.baseRevision === serverRevision ? env.board : null
    if (env.version === BEFORE_SERVER) return serverRevision === 0 ? env.board : null
    return null
  } catch {
    return null
  }
}

function compactBoardForQuota(board: BoardPayload): BoardPayload {
  const copy: BoardPayload = { ...board }
  if (Array.isArray(board.entities)) {
    copy.entities = board.entities.map((ent) => {
      if (!ent || typeof ent !== 'object') return ent
      const rec = { ...(ent as Record<string, unknown>) }
      delete rec.profile
      if (typeof rec.detail === 'string' && rec.detail.length > 1200) {
        rec.detail = rec.detail.slice(0, 1200) + '…'
      }
      return rec
    })
  }
  return copy
}

/** Copy the stage of `journalId` as it stands, made on `baseRevision`. */
export function writeStageCopy(journalId: string, baseRevision: number, board: BoardPayload): void {
  const env: Envelope = {
    version: VERSION,
    journalId,
    baseRevision,
    savedAt: Date.now(),
    board,
  }
  try {
    localStorage.setItem(KEY, JSON.stringify(env))
    return
  } catch {
    // Retry once with compact entity excerpts instead of wiping the copy on quota pressure.
  }
  try {
    const compactEnv: Envelope = { ...env, board: compactBoardForQuota(board) }
    localStorage.setItem(KEY, JSON.stringify(compactEnv))
  } catch {
    // Storage refused (e.g. strict private mode): keep whatever prior record exists rather than throwing.
  }
}

/**
 * The server kept `body` for `journalId` at `revision`: a copy that holds the
 * same board goes; a copy changed since stays, on the revision kept now.
 */
export function settleStageCopy(journalId: string, revision: number, body: string): void {
  let env: Envelope | null = null
  try {
    const raw = localStorage.getItem(KEY)
    env = raw ? (JSON.parse(raw) as Envelope) : null
  } catch {
    return
  }
  if (!env || env.version !== VERSION || env.journalId !== journalId || !env.board) return
  if (JSON.stringify(env.board) === body) {
    forgetBoard()
    return
  }
  if (typeof env.baseRevision === 'number' && env.baseRevision < revision) {
    writeStageCopy(journalId, revision, env.board)
  }
}

export function forgetBoard(): void {
  try {
    localStorage.removeItem(KEY)
  } catch {
    // Nothing further to do: the board was never kept in the first place.
  }
}
