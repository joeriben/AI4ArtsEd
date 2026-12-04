import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { sseEvents, DEFAULT_HEARTBEAT_TIMEOUT_MS, SseHeartbeatTimeoutError } from '../sseStream'
import { useLlmConnection, dismissRunInterruption } from '@/composables/useRunPlace'

const enc = new TextEncoder()

describe('sseStream — 0ms connection signal, run_phase interception, and 6s heartbeat watchdog', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    dismissRunInterruption()
  })

  afterEach(() => {
    dismissRunInterruption()
    vi.restoreAllMocks()
    vi.useRealTimers()
  })

  it('signals connecting immediately, intercepts run_phase without leaking to caller, and clears on clean end', async () => {
    const { connection } = useLlmConnection()
    let resolveFetch!: (r: Response) => void
    vi.spyOn(globalThis, 'fetch').mockImplementation(
      () => new Promise<Response>(r => { resolveFetch = r }),
    )

    const seen: Record<string, unknown>[] = []
    const pump = (async () => {
      for await (const ev of sseEvents('/api/chat/stream', { message: 'hi' })) {
        seen.push(ev)
      }
    })()

    // Immediately at 0 ms before fetch resolves:
    await Promise.resolve()
    expect(connection.value.status).toBe('active')
    expect(connection.value.phase).toBe('connecting')

    const stream = new ReadableStream<Uint8Array>({
      start(ctrl) {
        ctrl.enqueue(enc.encode('data: {"type":"run_phase","phase":"searching","step":1,"count":1}\n\n'))
        ctrl.enqueue(enc.encode('data: {"type":"token","text":"Hallo."}\n\n'))
        ctrl.enqueue(enc.encode('data: {"type":"done","reply":"Hallo."}\n\n'))
        ctrl.close()
      },
    })
    resolveFetch(new Response(stream, { status: 200, headers: { 'Content-Type': 'text/event-stream' } }))
    await pump

    expect(seen.map(e => e.type)).toEqual(['token', 'done'])
    expect(connection.value.status).toBe('idle')
  })

  it('aborts stalled stream after 6s of missing server heartbeats and marks connection interrupted', async () => {
    const { connection } = useLlmConnection()
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (_url, init) => {
      const signal = init?.signal
      const stream = new ReadableStream<Uint8Array>({
        start(ctrl) {
          ctrl.enqueue(enc.encode(': heartbeat\n\n'))
          ctrl.enqueue(enc.encode('data: {"type":"run_phase","phase":"reading","step":2,"count":2}\n\n'))
          signal?.addEventListener('abort', () => {
            try { ctrl.error(new DOMException('Heartbeat timeout', 'AbortError')) } catch { /*noop*/ }
          })
        },
      })
      return new Response(stream, { status: 200, headers: { 'Content-Type': 'text/event-stream' } })
    })

    let caught: unknown = null
    const pump = (async () => {
      try {
        for await (const _ev of sseEvents('/api/chat/stream', { message: 'plan' })) {
          // consume
        }
      } catch (e) {
        caught = e
      }
    })()

    await vi.advanceTimersByTimeAsync(2000)
    expect(connection.value.status).toBe('active')
    expect(connection.value.phase).toBe('reading')
    expect(connection.value.step).toBe(2)

    await vi.advanceTimersByTimeAsync(DEFAULT_HEARTBEAT_TIMEOUT_MS + 250)
    await pump

    expect(caught).toBeInstanceOf(SseHeartbeatTimeoutError)
    expect(connection.value.status).toBe('interrupted')
  })
})
