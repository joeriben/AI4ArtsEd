/**
 * Which model this device has running, and the live state of its stream
 * connection, for the platform-wide footer status (`components/LlmConnectionStatus.vue`)
 * and the quiet prompt phase line.
 *
 * WHERE THE ANSWER COMES FROM. From the connection the run is already holding.
 * `note_dispatch` and `note_phase` in `devserver/my_app/services/streaming_response.py`
 * write `model_place` and `run_phase` frames onto the request's own SSE stream,
 * alongside the 2-second `: heartbeat` comment. Nothing is polled plant-wide.
 *
 * Whoever wrote the line may take it away, and nobody else (`RunOwner`).
 */
import { computed, ref, shallowRef, type ComputedRef } from 'vue'

/** One model at work, exactly as the dispatch named it. */
export interface DispatchedModel {
  model: string
  local: boolean
}

export type RunOwner = object

export type RunPhaseKind =
  | 'connecting'
  | 'checking_image'
  | 'thinking'
  | 'searching'
  | 'reading'
  | 'checking'
  | 'writing'

export interface LlmConnectionSnapshot {
  status: 'idle' | 'active' | 'interrupted'
  phase: RunPhaseKind | null
  step: number
  count: number
  elapsedSeconds: number
  model: DispatchedModel | null
}

interface ActiveRunEntry {
  startedAt: number
  lastBeatAt: number
  phase: RunPhaseKind | null
  step: number
  count: number
}

const at = shallowRef<DispatchedModel | null>(null)
let owner: RunOwner | null = null

const activeRuns = new Map<RunOwner, ActiveRunEntry>()
let primaryStream: RunOwner | null = null
const interrupted = ref(false)
const stateRev = ref(0)
const nowMs = ref(Date.now())
let tickHandle: ReturnType<typeof setInterval> | null = null

function syncTicker(): void {
  if (activeRuns.size > 0) {
    if (tickHandle === null) {
      tickHandle = setInterval(() => {
        nowMs.value = Date.now()
      }, 1000)
      ;(tickHandle as unknown as { unref?: () => void })?.unref?.()
    }
  } else if (tickHandle !== null) {
    clearInterval(tickHandle)
    tickHandle = null
  }
}

function refreshPrimary(): void {
  if (primaryStream && activeRuns.has(primaryStream)) return
  const first = activeRuns.keys().next()
  primaryStream = first.done ? null : first.value
}

export function beginRunStream(by: RunOwner, initialPhase: RunPhaseKind | null = 'connecting'): void {
  const now = Date.now()
  if (!activeRuns.has(by)) {
    activeRuns.set(by, {
      startedAt: now,
      lastBeatAt: now,
      phase: initialPhase,
      step: 0,
      count: 0,
    })
  }
  interrupted.value = false
  nowMs.value = now
  refreshPrimary()
  syncTicker()
  stateRev.value++
}

export function touchRunBeat(by: RunOwner): void {
  const entry = activeRuns.get(by)
  if (!entry) return
  entry.lastBeatAt = Date.now()
}

export function noteRunPhase(payload: unknown, by: RunOwner): void {
  const data = payload as { phase?: unknown; step?: unknown; count?: unknown } | null | undefined
  if (!data || typeof data !== 'object') return
  let entry = activeRuns.get(by)
  if (!entry) {
    if (!data.phase) return
    const now = Date.now()
    entry = { startedAt: now, lastBeatAt: now, phase: null, step: 0, count: 0 }
    activeRuns.set(by, entry)
    interrupted.value = false
    nowMs.value = now
    refreshPrimary()
    syncTicker()
  }
  if ('phase' in data) {
    const raw = data.phase
    if (raw === null) {
      entry.phase = null
    } else if (
      raw === 'connecting' ||
      raw === 'checking_image' ||
      raw === 'thinking' ||
      raw === 'searching' ||
      raw === 'reading' ||
      raw === 'checking' ||
      raw === 'writing'
    ) {
      entry.phase = raw
    }
  }
  if (typeof data.step === 'number' && Number.isFinite(data.step) && data.step >= 0) {
    entry.step = Math.floor(data.step)
  }
  if (typeof data.count === 'number' && Number.isFinite(data.count) && data.count >= 0) {
    entry.count = Math.floor(data.count)
  }
  stateRev.value++
}

export function markRunInterrupted(by?: RunOwner): void {
  if (by) {
    activeRuns.delete(by)
    clearRunPlace(by)
    refreshPrimary()
    syncTicker()
  }
  interrupted.value = true
  stateRev.value++
}

export function dismissRunInterruption(): void {
  if (!interrupted.value) return
  interrupted.value = false
  stateRev.value++
}

export function endRunStream(by: RunOwner): void {
  const existed = activeRuns.delete(by)
  clearRunPlace(by)
  if (existed) {
    refreshPrimary()
    syncTicker()
    stateRev.value++
  }
}

export function noteRunPlace(payload: unknown, by: RunOwner): void {
  const data = payload as { model?: unknown; local?: unknown } | null | undefined
  if (data && 'model' in data && data.model === null) {
    clearRunPlace(by)
    return
  }
  const model = data && typeof data.model === 'string' ? data.model : ''
  if (!model) return
  if (owner !== null && owner !== by) return
  at.value = { model, local: !!data?.local }
  owner = by
  // A non-chat stream that dispatches a model without explicit run_phase leaves 'connecting'.
  const entry = activeRuns.get(by)
  if (entry && entry.phase === 'connecting') {
    entry.phase = null
    stateRev.value++
  }
}

export function clearRunPlace(by: RunOwner): void {
  if (owner !== by) return
  at.value = null
  owner = null
}

export function useRunPlace(): { place: ComputedRef<DispatchedModel | null> } {
  return { place: computed(() => at.value) }
}

export function useLlmConnection(): {
  connection: ComputedRef<LlmConnectionSnapshot>
  dismissInterruption: () => void
} {
  const connection = computed<LlmConnectionSnapshot>(() => {
    void stateRev.value
    const model = at.value
    if (primaryStream && activeRuns.has(primaryStream)) {
      const entry = activeRuns.get(primaryStream)!
      const elapsed = Math.max(0, Math.floor((nowMs.value - entry.startedAt) / 1000))
      return {
        status: 'active',
        phase: entry.phase,
        step: entry.step,
        count: entry.count,
        elapsedSeconds: elapsed,
        model,
      }
    }
    if (model) {
      return {
        status: 'active',
        phase: null,
        step: 0,
        count: 0,
        elapsedSeconds: 0,
        model,
      }
    }
    if (interrupted.value) {
      return {
        status: 'interrupted',
        phase: null,
        step: 0,
        count: 0,
        elapsedSeconds: 0,
        model: null,
      }
    }
    return {
      status: 'idle',
      phase: null,
      step: 0,
      count: 0,
      elapsedSeconds: 0,
      model: null,
    }
  })
  return { connection, dismissInterruption: dismissRunInterruption }
}

if (import.meta.hot) {
  import.meta.hot.dispose(() => {
    at.value = null
    owner = null
    activeRuns.clear()
    primaryStream = null
    interrupted.value = false
    syncTicker()
  })
}
