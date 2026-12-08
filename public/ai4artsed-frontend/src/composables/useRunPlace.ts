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

/** One tool call of a step (`devserver/my_app/services/turn_steps.py`).
 *  `object` and `outcome` are absent at kids and youth: there the server
 *  sends the kind alone, and the surface counts. */
export interface TurnStepCall {
  kind: string
  act: string
  object?: string
  outcome?: 'miss' | 'failed'
}

/** One step of a chat turn: the model call that opens it and the tools it asked
 *  for. `now` says what the running step is doing, and is null once it is over. */
export interface TurnStep {
  n: number
  calls: TurnStepCall[]
  returned: number
  refused: number
  now: 'model' | 'tools' | 'answer' | null
  part: number
  seconds: number | null
}

export interface LlmConnectionSnapshot {
  status: 'idle' | 'active' | 'interrupted'
  phase: RunPhaseKind | null
  step: number
  count: number
  elapsedSeconds: number
  model: DispatchedModel | null
  /** The turn's steps so far; empty outside a chat turn. */
  steps: TurnStep[]
  /** Seconds since this page first saw the running step, and the running call within it. */
  stepSeconds: number
  partSeconds: number
}

interface ActiveRunEntry {
  startedAt: number
  lastBeatAt: number
  phase: RunPhaseKind | null
  step: number
  count: number
  steps: TurnStep[]
  /** When this page first saw a running step (`s<n>`) and a call within it (`p<n>.<part>`). */
  seenAt: Map<string, number>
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
      steps: [],
      seenAt: new Map(),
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

function nonNegativeInt(v: unknown): number {
  return typeof v === 'number' && Number.isFinite(v) && v >= 0 ? Math.floor(v) : 0
}

function parseCall(raw: unknown): TurnStepCall | null {
  if (!raw || typeof raw !== 'object') return null
  const c = raw as Record<string, unknown>
  if (typeof c.kind !== 'string' || !c.kind || typeof c.act !== 'string') return null
  const call: TurnStepCall = { kind: c.kind, act: c.act }
  if (typeof c.object === 'string' && c.object) call.object = c.object
  if (c.outcome === 'miss' || c.outcome === 'failed') call.outcome = c.outcome
  return call
}

function parseSteps(raw: unknown[]): TurnStep[] {
  const out: TurnStep[] = []
  for (const r of raw) {
    if (!r || typeof r !== 'object') continue
    const s = r as Record<string, unknown>
    if (typeof s.n !== 'number' || !Number.isFinite(s.n) || s.n < 1) continue
    const now = s.now === 'model' || s.now === 'tools' || s.now === 'answer' ? s.now : null
    out.push({
      n: Math.floor(s.n),
      calls: Array.isArray(s.calls)
        ? s.calls.map(parseCall).filter((c): c is TurnStepCall => c !== null)
        : [],
      returned: nonNegativeInt(s.returned),
      refused: nonNegativeInt(s.refused),
      now,
      part: nonNegativeInt(s.part),
      seconds: typeof s.seconds === 'number' && Number.isFinite(s.seconds) && s.seconds >= 0
        ? s.seconds
        : null,
    })
  }
  return out
}

export function noteRunPhase(payload: unknown, by: RunOwner): void {
  const data = payload as
    | { phase?: unknown; step?: unknown; count?: unknown; steps?: unknown }
    | null
    | undefined
  if (!data || typeof data !== 'object') return
  let entry = activeRuns.get(by)
  if (!entry) {
    if (!data.phase) return
    const now = Date.now()
    entry = {
      startedAt: now,
      lastBeatAt: now,
      phase: null,
      step: 0,
      count: 0,
      steps: [],
      seenAt: new Map(),
    }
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
  if (Array.isArray(data.steps)) {
    entry.steps = parseSteps(data.steps)
    const running = entry.steps[entry.steps.length - 1]
    if (running && running.now !== null) {
      const now = Date.now()
      const stepKey = `s${running.n}`
      const partKey = `p${running.n}.${running.part}`
      if (!entry.seenAt.has(stepKey)) entry.seenAt.set(stepKey, now)
      if (!entry.seenAt.has(partKey)) entry.seenAt.set(partKey, now)
    }
  }
  stateRev.value++
}

function secondsSince(seenAt: Map<string, number>, key: string, nowMs: number): number {
  const at = seenAt.get(key)
  return at === undefined ? 0 : Math.max(0, Math.floor((nowMs - at) / 1000))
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

function activeSnapshot(entry: ActiveRunEntry, model: DispatchedModel | null): LlmConnectionSnapshot {
  const elapsed = Math.max(0, Math.floor((nowMs.value - entry.startedAt) / 1000))
  const running = entry.steps[entry.steps.length - 1]
  const live = running && running.now !== null ? running : null
  return {
    status: 'active',
    phase: entry.phase,
    step: entry.step,
    count: entry.count,
    elapsedSeconds: elapsed,
    model,
    steps: entry.steps,
    stepSeconds: live ? secondsSince(entry.seenAt, `s${live.n}`, nowMs.value) : 0,
    partSeconds: live ? secondsSince(entry.seenAt, `p${live.n}.${live.part}`, nowMs.value) : 0,
  }
}

/**
 * The state of ONE stream: the one the caller opened with `runOwner`. A reply
 * spot follows its own turn; the footer follows whichever stream came first
 * (`useLlmConnection`). Without this, Help's bubble listed the searches of a
 * Together turn running on the same page, and Together's spot stood empty
 * while a generation it had started was still rendering.
 */
export function useRunOf(by: () => RunOwner | null): ComputedRef<LlmConnectionSnapshot> {
  return computed<LlmConnectionSnapshot>(() => {
    void stateRev.value
    const key = by()
    const entry = key ? activeRuns.get(key) : undefined
    if (entry) return activeSnapshot(entry, key === owner ? at.value : null)
    return {
      status: 'idle',
      phase: null,
      step: 0,
      count: 0,
      elapsedSeconds: 0,
      model: null,
      steps: [],
      stepSeconds: 0,
      partSeconds: 0,
    }
  })
}

export function useLlmConnection(): {
  connection: ComputedRef<LlmConnectionSnapshot>
  dismissInterruption: () => void
} {
  const connection = computed<LlmConnectionSnapshot>(() => {
    void stateRev.value
    const model = at.value
    if (primaryStream && activeRuns.has(primaryStream)) {
      return activeSnapshot(activeRuns.get(primaryStream)!, model)
    }
    const quiet = { steps: [], stepSeconds: 0, partSeconds: 0 }
    if (model) {
      return {
        status: 'active',
        phase: null,
        step: 0,
        count: 0,
        elapsedSeconds: 0,
        model,
        ...quiet,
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
        ...quiet,
      }
    }
    return {
      status: 'idle',
      phase: null,
      step: 0,
      count: 0,
      elapsedSeconds: 0,
      model: null,
      ...quiet,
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
