/**
 * The stop at the trigger, in the shared run modules (UCD-771, 2026-12-14).
 *
 * - useRasterRun: `stop()` aborts the request of the step that is out (the
 *   step was handed `signal()`), runs no further step, and a failure the
 *   aborted step reports afterwards marks no cell: a stop is not a hole.
 * - useChatColumns: `stopRound()` aborts every column's turn of the round;
 *   each column that had not answered gets the failed line `common.stopped`,
 *   a column that had answered keeps its answer, Help is told nothing about
 *   the stopped round, and the next round runs as before.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

const turns: Array<{ body: any; signal?: AbortSignal; resolve: (v: { reply: string }) => void }> = []

vi.mock('@/lib/chatTurn', () => {
  class ChatStreamError extends Error {}
  class ChatNoReplyError extends Error {}
  return {
    ChatStreamError,
    ChatNoReplyError,
    chatTurn: (_url: string, body: unknown, options: { signal?: AbortSignal } = {}) =>
      new Promise((resolve, reject) => {
        turns.push({ body, signal: options.signal, resolve })
        options.signal?.addEventListener('abort', () => {
          const e = new Error('The operation was aborted.')
          e.name = 'AbortError'
          reject(e)
        }, { once: true })
      }),
  }
})

vi.mock('vue-i18n', async (importOriginal) => ({
  ...(await importOriginal<typeof import('vue-i18n')>()),
  useI18n: () => ({ t: (key: string) => key }),
}))

import { useRasterRun } from '../useRasterRun'
import { useChatColumns } from '../useChatColumns'
import { useSystemPromptAcrossModelsStore } from '@/stores/systemPromptAcrossModels'

vi.spyOn(console, 'warn').mockImplementation(() => {})

const settle = () => new Promise(r => setTimeout(r, 0))

describe('useRasterRun — stop()', () => {
  it('aborts the step that is out, runs no further step, and marks no cell for it', async () => {
    const run = useRasterRun()
    const seen: number[] = []
    let outSignal: AbortSignal | undefined
    const going = run.start([1, 2, 3], async step => {
      seen.push(step)
      outSignal = run.signal()
      await new Promise<void>((_resolve, reject) => {
        outSignal!.addEventListener('abort', () => reject(new Error('aborted')), { once: true })
      }).catch(() => {
        // What a surface does with a failed step: mark the hole.
        run.recordFailed(`cell-${step}`, 1, 'generationError.unknown')
      })
    })
    await settle()
    expect(seen).toEqual([1])
    expect(outSignal).toBeInstanceOf(AbortSignal)
    run.stop()
    await going
    expect(outSignal!.aborted).toBe(true)
    expect(seen).toEqual([1])
    expect(run.running.value).toBe(false)
    expect(run.cells.value['cell-1']).toBeUndefined()
    expect(run.signal()).toBeUndefined()
  })

  it('a run after a stop has a fresh signal and records its failures again', async () => {
    const run = useRasterRun()
    const first = run.start([1], () => new Promise<void>(() => {}))
    await settle()
    run.stop()
    await Promise.race([first, settle()])
    await run.start(['x'], async step => {
      expect(run.signal()?.aborted).toBe(false)
      run.recordFailed(`cell-${step}`, 1)
    })
    expect(run.cells.value['cell-x']?.failed).toBe(true)
  })
})

describe('useChatColumns — stopRound()', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    turns.length = 0
  })

  function surface(store: ReturnType<typeof useSystemPromptAcrossModelsStore>, recorded: unknown[]) {
    return useChatColumns(store, {
      tag: 'TEST',
      runs: idx => !!store.columns[idx]?.modelId,
      body: (idx, message, history) => ({ message, history, model: store.columns[idx]?.modelId }),
      sentWith: () => ({ models: store.columns.map(c => c.modelId) }),
      afterRound: sent => { recorded.push(sent) },
    })
  }

  it('aborts every open turn; answered columns keep their answer, the others say they were stopped', async () => {
    const store = useSystemPromptAcrossModelsStore()
    store.preselect(['a', 'b'])
    const recorded: unknown[] = []
    const cols = surface(store, recorded)
    cols.userInput.value = 'Hallo'
    const round = cols.sendToAll()
    expect(turns).toHaveLength(2)
    expect(turns.every(t => t.signal instanceof AbortSignal)).toBe(true)

    turns[0]!.resolve({ reply: 'A' })
    await settle()
    cols.stopRound()
    expect(cols.stopping.value).toBe(true)
    await round

    expect(turns[1]!.signal!.aborted).toBe(true)
    expect(cols.isSending.value).toBe(false)
    expect(cols.stopping.value).toBe(false)
    expect(store.columns[0]!.messages.map(m => m.content)).toEqual(['Hallo', 'A'])
    const stopped = store.columns[1]!.messages
    expect(stopped.map(m => m.content)).toEqual(['Hallo', 'common.stopped'])
    expect(stopped[1]!.failed).toBe(true)
    expect(recorded).toEqual([])
  })

  it('a surface that comes back while the round is out can still stop it', async () => {
    const store = useSystemPromptAcrossModelsStore()
    store.preselect(['a'])
    const first = surface(store, [])
    first.userInput.value = 'Hallo'
    const round = first.sendToAll()
    const second = surface(store, [])
    second.stopRound()
    await round
    expect(turns[0]!.signal!.aborted).toBe(true)
    expect(store.columns[0]!.messages.map(m => m.content)).toEqual(['Hallo', 'common.stopped'])
  })

  it('the next round runs as before', async () => {
    const store = useSystemPromptAcrossModelsStore()
    store.preselect(['a'])
    const recorded: unknown[] = []
    const cols = surface(store, recorded)
    cols.userInput.value = 'Eins'
    const r1 = cols.sendToAll()
    cols.stopRound()
    await r1
    cols.userInput.value = 'Zwei'
    const r2 = cols.sendToAll()
    expect(turns[1]!.signal!.aborted).toBe(false)
    turns[1]!.resolve({ reply: 'Antwort' })
    await r2
    expect(recorded).toHaveLength(1)
    expect(store.columns[0]!.messages.map(m => m.content)).toEqual(['Eins', 'common.stopped', 'Zwei', 'Antwort'])
  })
})
