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
 * How the board is read, saved, sent again, and taken from another window or
 * another owner is the protocol of composables/useKeptBoard.ts, which the
 * stage of a Together conversation (views/resona.vue) uses as well. Flow adds
 * the tab for a session without an account, with what a tab kept before
 * 2026-12-08 (`legacy`), and follows a change of course in the header of this
 * tab itself.
 */
import { useKeptBoard } from '@/composables/useKeptBoard'

export function useFlowBoardStore<T extends object>(opts: {
  snapshot: () => T
  apply: (board: T) => unknown
  reset: (board: T | null) => unknown
  /** The board as a tab kept it before 2026-12-08, or null; and its removal. */
  legacy: () => T | null
  clearLegacy: () => void
}) {
  const board = useKeptBoard<T>({
    label: 'FLOW-BOARD',
    path: () => '/api/flow/board',
    snapshot: opts.snapshot,
    apply: opts.apply,
    reset: opts.reset,
    tab: { key: 't2i_board', legacy: opts.legacy, clearLegacy: opts.clearLegacy },
    followSession: true,
  })
  return { load: board.load, ready: () => board.ready(), changed: board.changed }
}
