/**
 * One reader for every event stream this platform opens with a POST body,
 * including transport-level `model_place` / `run_phase` handling and the
 * 6-second heartbeat watchdog against silent connection drops.
 */
import {
  beginRunStream,
  clearRunPlace,
  endRunStream,
  markRunInterrupted,
  noteRunPhase,
  noteRunPlace,
  touchRunBeat,
  type RunPhaseKind,
} from '@/composables/useRunPlace'

/** Server sends `: heartbeat` every 2 s (`streaming_response.py`); 6 s silence means connection loss. */
export const DEFAULT_HEARTBEAT_TIMEOUT_MS = 6000

export interface SseOptions {
  /** Aborts the request AND the reading. */
  signal?: AbortSignal
  /** Extra headers. Content-Type is set for you. */
  headers?: Record<string, string>
  /** Told about a frame this reader dropped because its payload was not JSON. */
  onSkipped?: (payload: string, error: unknown) => void
  /** Max silence between chunks/heartbeats in ms (0 disables; defaults to 6000 ms in sseFrames). */
  heartbeatTimeoutMs?: number
  /** Shared stream identity token when opened by sseFrames. */
  runOwner?: object
  /** Initial run phase shown before server run_phase / model_place frames (default: 'connecting'). */
  initialPhase?: RunPhaseKind | null
}

export class SseNotStreamedError extends Error {
  status: number
  body: unknown
  contentType: string
  constructor(status: number, body: unknown, contentType: string) {
    super(`Not a stream: ${contentType || 'no content type'}`)
    this.name = 'SseNotStreamedError'
    this.status = status
    this.body = body
    this.contentType = contentType
  }
}

export class SseHttpError extends Error {
  status: number
  body: unknown
  constructor(status: number, body: unknown) {
    super(`HTTP ${status}`)
    this.name = 'SseHttpError'
    this.status = status
    this.body = body
  }
}

export class SseHeartbeatTimeoutError extends Error {
  timeoutMs: number
  constructor(timeoutMs: number) {
    super(`SSE stream silent for ${timeoutMs} ms`)
    this.name = 'SseHeartbeatTimeoutError'
    this.timeoutMs = timeoutMs
  }
}

export interface SseFrame<T = any> {
  event?: string
  data: T
  id?: number
}

function tookTransportFrame(frame: SseFrame<any>, owner: object): boolean {
  if (frame.event === 'model_place') {
    noteRunPlace(frame.data, owner)
    return true
  }
  if (
    frame.event === 'run_phase' ||
    (frame.event === undefined &&
      frame.data &&
      typeof frame.data === 'object' &&
      (frame.data as { type?: unknown }).type === 'run_phase')
  ) {
    noteRunPhase(frame.data, owner)
    return true
  }
  if (
    frame.event === undefined &&
    frame.data &&
    typeof frame.data === 'object' &&
    (frame.data as { type?: unknown }).type === 'token'
  ) {
    noteRunPhase({ phase: 'writing' }, owner)
  }
  return false
}

export async function* sseFrames<T = any>(
  url: string,
  body: unknown,
  options: SseOptions = {},
): AsyncGenerator<SseFrame<T>, void, void> {
  const thisRun = options.runOwner ?? {}
  beginRunStream(thisRun, options.initialPhase !== undefined ? options.initialPhase : 'connecting')
  try {
    let response: Response
    try {
      response = await fetch(url, {
        method: 'POST',
        // A form with files in it names its own type, with the boundary in it.
        headers: { ...(body instanceof FormData ? {} : { 'Content-Type': 'application/json' }), ...(options.headers || {}) },
        body: body instanceof FormData ? body : JSON.stringify(body),
        credentials: 'include',
        signal: options.signal,
      })
    } catch (err) {
      if (!options.signal?.aborted) {
        markRunInterrupted(thisRun)
      }
      throw err
    }

    if (!response.ok || !response.body) {
      if (!options.signal?.aborted && (response.status >= 500 || response.status === 0 || !response.body)) {
        markRunInterrupted(thisRun)
      }
      throw new SseHttpError(response.status, await response.json().catch(() => null))
    }

    const contentType = response.headers?.get('content-type') ?? ''
    if (contentType && !contentType.includes('text/event-stream')) {
      throw new SseNotStreamedError(
        response.status,
        await response.json().catch(() => null),
        contentType,
      )
    }

    touchRunBeat(thisRun)
    yield* readSseFrames<T>(response.body, {
      onSkipped: options.onSkipped,
      heartbeatTimeoutMs: options.heartbeatTimeoutMs ?? DEFAULT_HEARTBEAT_TIMEOUT_MS,
      signal: options.signal,
      runOwner: thisRun,
    })
  } finally {
    endRunStream(thisRun)
  }
}

export async function* sseEvents<T = any>(
  url: string,
  body: unknown,
  options: SseOptions = {},
): AsyncGenerator<T, void, void> {
  for await (const frame of sseFrames<T>(url, body, options)) yield frame.data
}

function readNextChunk(
  reader: ReadableStreamDefaultReader<Uint8Array>,
  timeoutMs: number,
  signal?: AbortSignal,
): Promise<ReadableStreamReadResult<Uint8Array>> {
  if (!timeoutMs || timeoutMs <= 0) {
    return reader.read()
  }
  return new Promise<ReadableStreamReadResult<Uint8Array>>((resolve, reject) => {
    const timer = setTimeout(() => {
      if (signal?.aborted) return
      reject(new SseHeartbeatTimeoutError(timeoutMs))
    }, timeoutMs)
    reader.read().then(
      (res) => {
        clearTimeout(timer)
        resolve(res)
      },
      (err) => {
        clearTimeout(timer)
        reject(err)
      },
    )
  })
}

export async function* readSseFrames<T = any>(
  stream: ReadableStream<Uint8Array>,
  options: Pick<SseOptions, 'onSkipped' | 'heartbeatTimeoutMs' | 'signal' | 'runOwner'> = {},
): AsyncGenerator<SseFrame<T>, void, void> {
  const reader = stream.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  const thisRun = options.runOwner ?? {}
  const timeoutMs = options.heartbeatTimeoutMs ?? 0
  let scanned = 0
  try {
    for (;;) {
      let chunk: ReadableStreamReadResult<Uint8Array>
      try {
        chunk = await readNextChunk(reader, timeoutMs, options.signal)
      } catch (err) {
        if (!options.signal?.aborted) {
          markRunInterrupted(thisRun)
        }
        throw err
      }
      const { done, value } = chunk
      if (done) break
      touchRunBeat(thisRun)
      buffer += decoder.decode(value, { stream: true })
      let cut = buffer.indexOf('\n\n', Math.max(0, scanned - 1))
      while (cut !== -1) {
        const frame = buffer.slice(0, cut)
        buffer = buffer.slice(cut + 2)
        const parsed = parseFrame<T>(frame, options.onSkipped)
        if (parsed !== undefined && !tookTransportFrame(parsed, thisRun)) yield parsed
        cut = buffer.indexOf('\n\n')
      }
      scanned = buffer.length
    }
    const tail = parseFrame<T>(buffer, options.onSkipped)
    if (tail !== undefined && !tookTransportFrame(tail, thisRun)) yield tail
  } finally {
    clearRunPlace(thisRun)
    endRunStream(thisRun)
    reader.cancel().catch(() => {})
  }
}

function parseFrame<T>(
  frame: string,
  onSkipped?: (payload: string, error: unknown) => void,
): SseFrame<T> | undefined {
  let event: string | undefined
  let id: number | undefined
  const pieces: string[] = []
  for (const line of frame.split('\n')) {
    const trimmed = line.trim()
    if (trimmed.startsWith('event:')) {
      event = trimmed.slice(6).trim() || undefined
    } else if (trimmed.startsWith('id:')) {
      const n = parseInt(trimmed.slice(3).trim(), 10)
      if (!Number.isNaN(n)) id = n
    } else if (trimmed.startsWith('data:')) {
      pieces.push(trimmed.slice(5).trim())
    }
  }
  const payload = pieces.join('\n')
  if (!payload || payload === '[DONE]') return undefined
  try {
    return { event, data: JSON.parse(payload) as T, id }
  } catch (error) {
    onSkipped?.(payload, error)
    return undefined
  }
}
