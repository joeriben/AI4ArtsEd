/**
 * BOARD MEMORY — what the Together surface and shelves keep across a reload.
 *
 * WHY IT IS HERE AND NOT IN THE JOURNAL
 *   The journal is the workshop's record and lives on the server: the dialogue,
 *   the media intents, what came of them. What this keeps is a different and
 *   smaller thing, and it belongs to the browser — WHERE the cards lie across
 *   Eigenes Regal, stage, and Agent-Regal, which shelves are folded, and what
 *   somebody wrote on a note. Losing it must never mean losing the record, and
 *   it never does: the two are written separately and read separately.
 *
 * IT FOLLOWS THE ACTIVE CONVERSATION (AND ROTATES WHEN NONE IS ACTIVE)
 *   As long as `restoreJournal()` resumes an active conversation
 *   (`resona_active_journal`, verified on the server for owner scope and
 *   retention), its shelves and stage belong to that conversation even across
 *   midnight (`00:00 UTC`) or the next workshop day on the same browser
 *   (`browser_id`). When no conversation is active (or a shared classroom iPad
 *   opens a new day / seat whose prior journal was expired or refused), the
 *   board falls back to strict daily `deviceId` rotation.
 *
 * IT IS ALLOWED TO FAIL GRACEFULLY
 *   A private window refuses `localStorage` and a full quota throws. Nothing
 *   here raises: on quota pressure it retries once with compact entity excerpts
 *   (since full library dossiers reload via `/api/resona/library/<doc_id>`)
 *   rather than wiping an existing shelf.
 */

const KEY = 'resona_board'

/** Raised when the shape the view writes changes; an older board is dropped
 *  rather than read wrong. 4 (2026-12-04): viewport-bound CSS-Grid stage
 *  without pan/zoom world coords, direct literature/scenario filing in
 *  Agent-Regal, and per-item shelf placement (`user` | `center` | `agent`). */
const VERSION = 4

export type BoardPayload = Record<string, unknown>

interface Envelope {
  version: number
  deviceId: string
  browserId?: string
  journalId?: string | null
  savedAt: number
  board: BoardPayload
}

/** Extract the persistent browser identity stem without `-gN` or `_YYYY-MM-DD`. */
export function browserIdOf(deviceOrJournalId: string | null | undefined): string {
  if (!deviceOrJournalId || typeof deviceOrJournalId !== 'string') return ''
  return deviceOrJournalId
    .trim()
    .replace(/-g\d+$/, '')
    .replace(/_20\d\d-\d\d-\d\d$/, '')
}

export function readBoard(deviceId: string, activeJournalId?: string | null): BoardPayload | null {
  let raw: string | null = null
  try {
    raw = localStorage.getItem(KEY)
  } catch {
    return null
  }
  if (!raw) return null
  try {
    const env = JSON.parse(raw) as Envelope | null
    if (!env || env.version !== VERSION || !env.board || typeof env.board !== 'object') return null

    const currentBrowser = browserIdOf(deviceId)
    const savedBrowser = env.browserId || browserIdOf(env.deviceId)
    if (!currentBrowser || savedBrowser !== currentBrowser) return null

    const activeJid = typeof activeJournalId === 'string' && activeJournalId.trim()
      ? activeJournalId.trim()
      : null

    if (activeJid) {
      if (typeof env.journalId === 'string' && env.journalId.length > 0) {
        return env.journalId === activeJid ? env.board : null
      }
      if (env.journalId === null) {
        // Saved before a journal id was minted (e.g. pre-first-turn drop or paused journal).
        return (
          env.deviceId === deviceId ||
          activeJid === env.deviceId ||
          activeJid.startsWith(`${env.deviceId}-g`)
        ) ? env.board : null
      }
      // Legacy VERSION 4 envelope written before `journalId` was stamped:
      // belongs to the same browser's active conversation and gets stamped once confirmed.
      return env.board
    }

    // No active journal: never leak a finished/expired journal's shelf; allow only same-day pre-journal state.
    if (typeof env.journalId === 'string' && env.journalId.length > 0) return null
    return env.deviceId === deviceId ? env.board : null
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

export function writeBoard(deviceId: string, board: BoardPayload, journalId?: string | null): void {
  const normalizedJid = typeof journalId === 'string' && journalId.trim() ? journalId.trim() : null
  const env: Envelope = {
    version: VERSION,
    deviceId,
    browserId: browserIdOf(deviceId),
    journalId: normalizedJid,
    savedAt: Date.now(),
    board,
  }
  try {
    localStorage.setItem(KEY, JSON.stringify(env))
    return
  } catch {
    // Retry once with compact entity excerpts instead of wiping both shelves on quota pressure.
  }
  try {
    const compactEnv: Envelope = { ...env, board: compactBoardForQuota(board) }
    localStorage.setItem(KEY, JSON.stringify(compactEnv))
  } catch {
    // Storage refused (e.g. strict private mode): keep whatever prior record exists rather than throwing.
  }
}

export function forgetBoard(): void {
  try {
    localStorage.removeItem(KEY)
  } catch {
    // Nothing further to do: the board was never kept in the first place.
  }
}
