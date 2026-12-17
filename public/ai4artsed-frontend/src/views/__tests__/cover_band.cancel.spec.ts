/**
 * Re-enactment can be stopped at its trigger (UCD-771, 2026-12-14).
 *
 * The chain and the song made again are each one EventSource stream to
 * /api/parrot/*. Held here:
 *
 * - the trigger is cancellable;
 * - the press closes the stream, the run ends (`busy` false) and the station
 *   at work goes back to not run, without a failure line; what answered stays;
 * - after a stop in the song made again, the lyrics kept on the server can be
 *   sung again, and the songs before stay;
 * - leaving the page closes the stream.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, shallowMount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'
import ShellRun from '@/components/ShellRun.vue'
import CoverBand from '../cover_band.vue'

/** A stream the test speaks for. */
class FakeEventSource {
  static made: FakeEventSource[] = []
  onmessage: ((e: { data: string }) => void) | null = null
  onerror: (() => void) | null = null
  closed = false
  constructor(public url: string) { FakeEventSource.made.push(this) }
  close() { this.closed = true }
  say(event: Record<string, unknown>) { this.onmessage?.({ data: JSON.stringify(event) }) }
}

let wrapper: VueWrapper | null = null

beforeEach(() => {
  FakeEventSource.made = []
  i18n.global.locale.value = 'en'
  setActivePinia(createPinia())
  vi.stubGlobal('EventSource', FakeEventSource)
  vi.stubGlobal('fetch', vi.fn(() => Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({}) })))
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = null
  vi.unstubAllGlobals()
})

async function mountWithTake() {
  wrapper = shallowMount(CoverBand, {
    global: { plugins: [i18n], stubs: { ShellRun: true }, provide: { shellFrame: false } },
  })
  ;(wrapper.vm as any).recordingId = 'rec1'
  await flushPromises()
  return wrapper
}

describe('Re-enactment — the stop at the trigger', () => {
  it('closes the chain, keeps what answered and puts the station at work back without a failure', async () => {
    const view = await mountWithTake()
    const vm = view.vm as any
    const run = view.findComponent(ShellRun)
    expect(run.props('cancellable')).toBe(true)

    run.vm.$emit('run')
    await flushPromises()
    expect(run.props('running')).toBe(true)
    expect(FakeEventSource.made).toHaveLength(1)
    const source = FakeEventSource.made[0]!
    expect(source.url).toContain('/api/parrot/stream/rec1')

    source.say({ station: 'ranked', status: 'running', model: 'CLAP · MuQ' })
    source.say({ station: 'ranked', status: 'done', model: 'CLAP', ranking: [{ label: 'rain', score: 0.4 }], ms: 900 })
    source.say({ station: 'words', status: 'running', model: 'Whisper' })
    await flushPromises()

    run.vm.$emit('cancel')
    await flushPromises()

    expect(source.closed).toBe(true)
    expect(run.props('running')).toBe(false)
    expect(vm.status).toEqual({ ranked: 'done', words: 'idle', written: 'idle', sung: 'idle' })
    expect(vm.stationModel.words).toBe('')
    expect(vm.error).toBe('')
    expect(view.findAll('.err')).toHaveLength(0)
    // No second stream, and the recording is used up as after any chain.
    expect(FakeEventSource.made).toHaveLength(1)
    expect(run.props('ready')).toBe(false)
  })

  it('a song made again stops, the songs before stay, and the lyrics can be sung again', async () => {
    const view = await mountWithTake()
    const vm = view.vm as any
    const run = view.findComponent(ShellRun)
    run.vm.$emit('run')
    await flushPromises()
    const chain = FakeEventSource.made[0]!
    chain.say({ station: 'ranked', status: 'done', model: 'CLAP', ranking: [] })
    chain.say({ station: 'words', status: 'done', model: 'Whisper', text: 'la la' })
    chain.say({ station: 'written', status: 'done', model: 'LLM', lyrics: 'la', tags: 'pop', kept: true })
    chain.say({ station: 'sung', status: 'done', model: 'HeartMuLa', take: 1, ms: 1000 })
    chain.say({ station: 'chain', status: 'complete' })
    await flushPromises()
    expect(vm.songs).toHaveLength(1)
    expect(run.props('ready')).toBe(true)

    run.vm.$emit('run')
    await flushPromises()
    const again = FakeEventSource.made[1]!
    expect(again.url).toContain('/api/parrot/sing-again/rec1')
    again.say({ station: 'sung', status: 'running', model: 'VoxCPM2' })
    await flushPromises()

    run.vm.$emit('cancel')
    await flushPromises()

    expect(again.closed).toBe(true)
    expect(run.props('running')).toBe(false)
    expect(vm.status.sung).toBe('idle')
    expect(vm.failedMachine).toBe('')
    expect(vm.songs).toHaveLength(1)
    expect(view.findAll('.err')).toHaveLength(0)
    expect(run.props('ready')).toBe(true)
  })

  it('leaving the page closes the stream', async () => {
    const view = await mountWithTake()
    view.findComponent(ShellRun).vm.$emit('run')
    await flushPromises()
    view.unmount()
    wrapper = null
    expect(FakeEventSource.made[0]!.closed).toBe(true)
  })
})
