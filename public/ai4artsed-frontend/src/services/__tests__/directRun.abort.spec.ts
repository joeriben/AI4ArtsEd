/**
 * A run its caller stopped is said as a stop, wherever the abort lands
 * (services/directRun.ts, UCD-771).
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { isAbortError, postStreamedRun, RunAbortedError } from '../directRun'

const fetchMock = vi.fn<typeof fetch>()

beforeEach(() => {
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  fetchMock.mockReset()
  vi.unstubAllGlobals()
})

function abortError(): Error {
  const e = new Error('The operation was aborted.')
  e.name = 'AbortError'
  return e
}

/** A stream whose reads are answered by `read`. */
function streamWith(read: () => Promise<ReadableStreamReadResult<Uint8Array>>): Response {
  return {
    ok: true,
    status: 200,
    headers: { get: () => 'text/event-stream' },
    json: () => Promise.resolve(null),
    body: { getReader: () => ({ read, cancel: () => Promise.resolve() }) },
  } as unknown as Response
}

describe('postStreamedRun - the caller stops the run', () => {
  it('stopped while the request is still being sent', async () => {
    const ctl = new AbortController()
    fetchMock.mockImplementation(() => {
      ctl.abort()
      return Promise.reject(abortError())
    })
    const err = await postStreamedRun('/api/text/bbq-probe', {}, { signal: ctl.signal }).catch((e) => e)
    expect(err).toBeInstanceOf(RunAbortedError)
    expect(isAbortError(err)).toBe(true)
  })

  it('stopped while the frames are being read', async () => {
    const ctl = new AbortController()
    const enc = new TextEncoder()
    let n = 0
    fetchMock.mockResolvedValue(streamWith(() => {
      n++
      if (n === 1) return Promise.resolve({ done: false, value: enc.encode(': heartbeat\n\n') })
      ctl.abort()
      return Promise.reject(abortError())
    }))
    const err = await postStreamedRun('/api/text/bias-probe', {}, { signal: ctl.signal }).catch((e) => e)
    expect(err).toBeInstanceOf(RunAbortedError)
  })

  it('stopped between two frames, where the stream just ends: a stop, not a tear', async () => {
    const ctl = new AbortController()
    let n = 0
    fetchMock.mockResolvedValue(streamWith(() => {
      n++
      if (n === 1) ctl.abort()
      return Promise.resolve({ done: true, value: undefined })
    }))
    const err = await postStreamedRun('/api/schema/pipeline/direct', {}, { signal: ctl.signal }).catch((e) => e)
    expect(err).toBeInstanceOf(RunAbortedError)
    expect(String(err.message)).not.toMatch(/Network error/)
  })

  it('a stream that tears without a stop is still a torn stream', async () => {
    fetchMock.mockResolvedValue(streamWith(() => Promise.resolve({ done: true, value: undefined })))
    const err = await postStreamedRun('/api/schema/pipeline/direct', {}).catch((e) => e)
    expect(isAbortError(err)).toBe(false)
    expect(String(err.message)).toMatch(/Network error/)
  })
})

describe('isAbortError', () => {
  it('knows the transport\'s stop, fetch\'s and axios\'s', () => {
    expect(isAbortError(new RunAbortedError())).toBe(true)
    expect(isAbortError(abortError())).toBe(true)
    expect(isAbortError({ name: 'CanceledError', code: 'ERR_CANCELED' })).toBe(true)
  })

  it('a failure is no stop', () => {
    expect(isAbortError(new Error('Request failed with status code 500'))).toBe(false)
    expect(isAbortError(null)).toBe(false)
    expect(isAbortError(undefined)).toBe(false)
  })
})
