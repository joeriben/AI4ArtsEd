/**
 * A caller's signal ends the generation stream (UCD-615 S13).
 *
 * The comparison views pass one and abort it when the page is left or a model
 * leaves the selection. Closing the EventSource is what the backend reads as
 * the reader leaving: it cancels the run and frees its slot. Without a signal
 * the stream stays open past the page, as it always has.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

const opened: StandInEventSource[] = []

class StandInEventSource {
  static CLOSED = 2
  readyState = 1
  closed = false
  onerror: (() => void) | null = null
  private listeners: Record<string, ((ev: any) => void)[]> = {}
  constructor(public url: string) {
    opened.push(this)
  }
  addEventListener(name: string, fn: (ev: any) => void) {
    ;(this.listeners[name] ||= []).push(fn)
  }
  removeEventListener() {}
  emit(name: string, data: unknown) {
    for (const fn of this.listeners[name] || []) fn({ data: JSON.stringify(data) })
  }
  close() {
    this.closed = true
    this.readyState = StandInEventSource.CLOSED
  }
}

import { useGenerationStream } from '../useGenerationStream'

beforeEach(() => {
  opened.length = 0
  setActivePinia(createPinia())
  vi.stubGlobal('EventSource', StandInEventSource)
  vi.spyOn(console, 'log').mockImplementation(() => {})
  vi.spyOn(console, 'warn').mockImplementation(() => {})
})

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

const PARAMS = { prompt: 'a house', output_config: 'sd35_large' }

describe('executeWithStreaming with a signal', () => {
  it('closes the stream and resolves as cancelled when the signal aborts', async () => {
    const stream = useGenerationStream()
    const page = new AbortController()
    const run = stream.executeWithStreaming(PARAMS, { signal: page.signal })
    await Promise.resolve()
    expect(opened).toHaveLength(1)

    page.abort()

    await expect(run).resolves.toEqual({ status: 'cancelled' })
    expect(opened[0]!.closed).toBe(true)
    expect(stream.isExecuting.value).toBe(false)
  })

  it('opens no stream for a signal that is already aborted', async () => {
    const stream = useGenerationStream()
    const page = new AbortController()
    page.abort()
    await expect(stream.executeWithStreaming(PARAMS, { signal: page.signal }))
      .resolves.toEqual({ status: 'cancelled' })
    expect(opened).toHaveLength(0)
  })

  it('leaves a finished run alone when the signal aborts afterwards', async () => {
    const stream = useGenerationStream()
    const page = new AbortController()
    const run = stream.executeWithStreaming(PARAMS, { signal: page.signal })
    await Promise.resolve()
    opened[0]!.emit('complete', { run_id: 'r1', media_output: {} })
    const first = await run
    expect(first.status).toBe('success')
    expect(stream.currentStage.value).toBe('complete')

    page.abort()

    // The listener went with the run: the finished state stays as it is.
    expect(stream.currentStage.value).toBe('complete')
  })
})
