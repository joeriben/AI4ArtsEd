/**
 * useLiveTextRun — one run of the live text, and the controls moved while it
 * writes.
 *
 * Pulled out of views/live_text.vue on 2026-11-22, when the Dahl machine
 * (views/live_text_dahl.vue) needed the same run: the stream of POST
 * /api/text/live, and the sends to POST /api/text/live/<run_id>/controls.
 * What a surface sends as the run's body, and how it names a move for Help,
 * stays the surface's.
 *
 * Controls in hand: at most one send per SEND_EVERY_MS, the last value wins,
 * and a move made inside the interval is sent as the trailing one. A send that
 * failed is laid back under what was moved since and goes again after
 * RETRY_MS, so that the run does not keep a value the control no longer shows.
 */
import { onBeforeUnmount, ref, type Ref } from 'vue'
import { useI18n } from 'vue-i18n'
import type { LiveToken } from '@/components/LiveTextField.vue'
import { bringFailureIntoView, refusalKeyOf, reportRefusal } from '@/composables/useLabRun'
import { SseHttpError, SseNotStreamedError, sseEvents } from '@/lib/sseStream'
import { apiBase } from '@/services/labApi'

/** What goes to the controls route; every part optional. */
export interface LiveControlPatch {
  temperature?: number
  strengths?: Record<string, number>
  shares?: Record<string, number>
  tempo?: number
}

/** One event of the stream, as far as a surface reads it. */
interface LiveEvent {
  type: 'run' | 'words' | 'blocked' | 'done' | 'error'
  run_id?: string
  seed?: number
  tokens?: LiveToken[]
  error?: string
}

/** At most one send of controls per run in this many milliseconds. */
const SEND_EVERY_MS = 100
/** How many control moves travel to Help. */
const MOVES_IN_CONTEXT = 40
/** A send of controls that failed goes again after this long. */
const RETRY_MS = 1000

/**
 * @param errLine the line the run's failures are said in, brought into view
 *   when one comes.
 * @param describe how a send that went through is named for Help; an empty
 *   string leaves it out.
 */
export function useLiveTextRun(
  errLine: Ref<HTMLElement | null>,
  describe: (patch: LiveControlPatch) => string,
) {
  const { t } = useI18n()

  /** Why the run ended, or why a control did not reach it. */
  const prepErr = ref('')
  const running = ref(false)
  /** The stop was pressed and the run has not ended yet (UCD-771). */
  const stopping = ref(false)
  /** One array of tokens per released word, oldest first. */
  const segments = ref<LiveToken[][]>([])
  const runSeed = ref<number | null>(null)
  /** What reached the run, for Help: one line per send that went through. */
  const moves = ref<{ at: number; text: string }[]>([])

  let controller: AbortController | null = null
  let runId: string | null = null
  let runStartedAt = 0

  /** A refusal or a failure in the route's own words, safety blocks as every other view says them. */
  function say(body: unknown, fallback: string) {
    const key = refusalKeyOf(body)
    if (key) {
      reportRefusal(body)
      prepErr.value = t(key)
      return
    }
    const cause = body && typeof body === 'object' ? (body as { error?: unknown }).error : null
    prepErr.value = typeof cause === 'string' && cause ? cause : fallback
  }

  /** The run has ended on a refusal or a failure: say it, where it can be seen. */
  function failed(body: unknown, fallback: string) {
    say(body, fallback)
    void bringFailureIntoView(errLine)
  }

  /**
   * Closes the connection: the server ends the run when the connection goes.
   * The trigger in the bar and the stop in the column both call this.
   */
  function stop() {
    if (!controller || controller.signal.aborted) return
    stopping.value = true
    controller.abort()
  }

  /** Start a run with this body; resolves when it has ended, however it ended. */
  async function start(body: Record<string, unknown>) {
    prepErr.value = ''
    segments.value = []
    runSeed.value = null
    moves.value = []
    runStartedAt = Date.now()
    running.value = true
    stopping.value = false

    const mine = new AbortController()
    controller = mine
    let ended = false
    try {
      for await (const ev of sseEvents<LiveEvent>(`${apiBase()}/api/text/live`, body, { signal: mine.signal })) {
        if (ev.type === 'run') {
          runId = ev.run_id ?? null
          runSeed.value = typeof ev.seed === 'number' ? ev.seed : null
          // Moves made before the id arrived go out now.
          if (hasPending()) schedule()
        } else if (ev.type === 'words') {
          if (Array.isArray(ev.tokens) && ev.tokens.length) segments.value.push(ev.tokens)
        } else if (ev.type === 'blocked') {
          failed(ev, '')
          ended = true
          break
        } else if (ev.type === 'error') {
          failed(ev, t('liveText.connectionLost'))
          ended = true
          break
        } else if (ev.type === 'done') {
          ended = true
          break
        }
      }
      if (!ended && !mine.signal.aborted) failed(null, t('liveText.connectionLost'))
    } catch (e) {
      if (mine.signal.aborted) {
        // Stopped on purpose: nothing to say.
      } else if (e instanceof SseHttpError) {
        failed(e.body, `HTTP ${e.status}`)
      } else if (e instanceof SseNotStreamedError) {
        failed(e.body, `HTTP ${e.status}`)
      } else {
        failed(null, e instanceof Error ? e.message : String(e))
      }
    } finally {
      // A later run may already stand where this one was; only the run that is
      // current lets go of the shared state.
      if (controller === mine) {
        controller = null
        endRun()
      }
    }
  }

  function endRun() {
    if (sendTimer !== null) { clearTimeout(sendTimer); sendTimer = null }
    // A send still out belongs to the run that has ended: it is called off, and
    // it holds up nothing of the next run.
    sendCtl?.abort()
    sendCtl = null
    pending = {}
    controlFailure = ''
    runId = null
    running.value = false
    stopping.value = false
  }

  let pending: LiveControlPatch = {}
  let sendTimer: ReturnType<typeof setTimeout> | null = null
  let lastSentAt = 0
  /** The send that is out, if one is: one at a time, and the end of its run aborts it. */
  let sendCtl: AbortController | null = null
  /** The failure of a send the error line shows; a later send that goes through takes it away. */
  let controlFailure = ''

  function hasPending(): boolean {
    return pending.temperature !== undefined
      || pending.tempo !== undefined
      || (pending.strengths !== undefined && Object.keys(pending.strengths).length > 0)
      || (pending.shares !== undefined && Object.keys(pending.shares).length > 0)
  }

  /** `over` laid on `under`, value by value. */
  function merged(under: LiveControlPatch, over: LiveControlPatch): LiveControlPatch {
    const out: LiveControlPatch = { ...under }
    if (over.temperature !== undefined) out.temperature = over.temperature
    if (over.tempo !== undefined) out.tempo = over.tempo
    if (under.strengths || over.strengths) out.strengths = { ...under.strengths, ...over.strengths }
    if (under.shares || over.shares) out.shares = { ...under.shares, ...over.shares }
    return out
  }

  /** A control moved: it goes to the run, if one is going. */
  function queue(patch: LiveControlPatch) {
    if (!running.value) return
    pending = merged(pending, patch)
    if (runId !== null) schedule()
  }

  function schedule(wait?: number) {
    if (sendTimer !== null || sendCtl !== null) return
    sendTimer = setTimeout(flush, wait ?? Math.max(0, lastSentAt + SEND_EVERY_MS - Date.now()))
  }

  function noteMoves(body: LiveControlPatch) {
    const text = describe(body)
    if (!text) return
    moves.value.push({ at: Date.now() - runStartedAt, text })
    if (moves.value.length > MOVES_IN_CONTEXT) moves.value.shift()
  }

  async function flush() {
    sendTimer = null
    const id = runId
    if (id === null || !hasPending() || sendCtl !== null) return
    const body = pending
    pending = {}
    lastSentAt = Date.now()
    const ctl = new AbortController()
    sendCtl = ctl
    let failure = ''
    try {
      const resp = await fetch(`${apiBase()}/api/text/live/${encodeURIComponent(id)}/controls`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
        credentials: 'include',
        signal: ctl.signal,
      })
      if (resp.ok) {
        if (runId === id) noteMoves(body)
      } else if (resp.status !== 404) {
        // 404: the run has ended and the server has already let go of it. Silent.
        failure = `HTTP ${resp.status}`
        try {
          const data = await resp.json()
          if (data && typeof data.error === 'string' && data.error) failure = data.error
        } catch { /* no JSON body: the status is all there is */ }
      }
    } catch (e) {
      if (!ctl.signal.aborted) failure = e instanceof Error ? e.message : String(e)
    } finally {
      if (sendCtl === ctl) sendCtl = null
    }
    // The run may have ended, and another begun, while the send was out: what
    // was moved for the one standing now goes to it.
    if (runId !== id) {
      if (runId !== null && hasPending()) schedule()
      return
    }
    if (failure) {
      controlFailure = failure
      prepErr.value = failure
      pending = merged(body, pending)
      schedule(RETRY_MS)
      return
    }
    if (controlFailure && prepErr.value === controlFailure) prepErr.value = ''
    controlFailure = ''
    if (hasPending()) schedule()
  }

  onBeforeUnmount(() => {
    // The connection goes with the page, and the server ends the run with it.
    controller?.abort()
    if (sendTimer !== null) { clearTimeout(sendTimer); sendTimer = null }
    sendCtl?.abort()
  })

  return { prepErr, running, stopping, segments, runSeed, moves, start, stop, queue }
}
