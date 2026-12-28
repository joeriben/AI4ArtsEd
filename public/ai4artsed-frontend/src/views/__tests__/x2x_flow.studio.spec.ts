/**
 * What the Flow hands to the 3D studio, picked behind the 3D icon: the
 * pictures, videos and 3D models that lie in the zone, and the words.
 *
 * Nothing here reaches a model or the server. The studio itself draws on WebGL,
 * which jsdom has not got: what it is opened with is read here, not shown.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'

const post = vi.hoisted(() => vi.fn())
vi.mock('@google/model-viewer', () => ({}))
vi.mock('@/components/Scene3dEditor.vue', () => ({ __esModule: true, default: { template: '<i />' } }))
vi.mock('@/services/scene3dFiles', async (original) => ({ ...(await original<object>()), keepScene: vi.fn() }))
vi.mock('@/composables/useLabRun', async (original) => ({ ...(await original<object>()), apiPost: post }))

import { keepScene } from '@/services/scene3dFiles'
import X2X from '../x2x_flow.vue'

class NoWatcher {
  observe() {}
  unobserve() {}
  disconnect() {}
}
const browser = globalThis as any
browser.ResizeObserver ??= NoWatcher
browser.IntersectionObserver ??= NoWatcher
browser.matchMedia ??= () => ({
  matches: false, media: '', addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {},
})
browser.scrollTo ??= () => {}

const asked: string[] = []
const COW = { name: 'cow', what: 'a brown cow', size: [2, 1.5, 0.7], count: 1, library: null }

let w: VueWrapper<any>
let vm: any
beforeEach(async () => {
  const pinia = createPinia()
  setActivePinia(pinia)
  asked.length = 0
  post.mockReset()
  post.mockResolvedValue({ objects: [COW] })
  vi.stubGlobal('EventSource', class {
    static CLOSED = 2
    readyState = 1
    constructor(url: string) { asked.push(url) }
    addEventListener() {}
    removeEventListener() {}
    close() {}
  })
  vi.stubGlobal('fetch', vi.fn(async (url: unknown) => {
    asked.push(String(url))
    return { ok: true, status: 200, headers: { get: () => 'application/json' }, json: async () => ({}), text: async () => '{}' }
  }))
  w = mount(X2X, { global: { plugins: [i18n, pinia] } })
  vm = w.vm
  await flushPromises()
  asked.length = 0
})
afterEach(() => {
  w?.unmount()
  vi.unstubAllGlobals()
})

async function picture(more: object = {}, at = 0) {
  const it = vm.addImage(`/api/media/image/run_${at}/0`, vm.zone.x - 95 + at, vm.zone.y - 75)
  Object.assign(it, { path: `/p${at}.png`, meta: { prompt: 'a red door', config: 'sd35_large' } }, more)
  await flushPromises()
  return it
}
const video = (at = 10) => picture({ kind: 'video', src: '/api/media/video/run_v', path: undefined, meta: undefined }, at)
async function mesh() {
  const it = vm.addMesh('/api/media/3d/run_m', '/thumb.png', 'run_m', vm.zone.x - 140, vm.zone.y - 140)
  await flushPromises()
  return it
}
/** Words that need no interception: a box of that station lies in the zone. */
async function words(text: string) {
  Object.assign(vm.addText(vm.zone.x - 125, vm.zone.y - 60), { text, station: 'interception' })
  await flushPromises()
}
async function pick() {
  vm.manualMedium = '3d'
  vm.manualModel = 'scene3d'
  await flushPromises()
}
const things = () => vm.scene3dOpen?.things.map((one: any) => [one.src, one.flat])
/** What the window leaves on closing, as the server answers it. */
const kept = (replaces: object = {}) => ({ mesh: new Blob(), still: new Blob(), names: ['cow'], replaces })
const ENTRY = { ...COW, id: 1, found: null, source: '*built', text: 'a cow beside a tree', made: [] }

describe('3D studio, picked behind the 3D icon', () => {
  it('is the one way in: the first box has no button for what lies in the zone', async () => {
    await picture()
    await video()
    await mesh()
    expect(w.find('.nd.mix button').exists()).toBe(false)
  })

  it('opens the pictures, videos and 3D models of the zone together', async () => {
    await picture()
    await video()
    await mesh()
    await pick()
    await vm.runGenerate()
    expect(things()).toEqual([
      ['/api/media/image/run_0/0', 'image'], ['/api/media/video/run_v', 'video'], ['/api/media/3d/run_m', undefined],
    ])
    expect(vm.scene3dOpen.things[0]).toMatchObject({ prompt: 'a red door' })
    expect(vm.scene3dOpen.wanted).toBeUndefined()
  })

  it('has nothing to open with a picture that was refused, or one outside the zone', async () => {
    const it = await picture({ failed: true })
    await pick()
    expect(vm.canRun).toBe(false)
    Object.assign(it, { failed: false, x: vm.zone.x + 2 * vm.zone.r })
    await flushPromises()
    expect(vm.canRun).toBe(false)
  })

  it('opens the list the table keeps, in an empty zone too', async () => {
    await pick()
    expect(vm.canRun).toBe(false)
    vm.scene3dList = [ENTRY]
    await flushPromises()
    expect(vm.canRun).toBe(true)
    await vm.runGenerate()
    expect(things()).toEqual([])
    expect(vm.scene3dOpen.wanted).toBeUndefined()
  })

  it('does not split the words again whose list the table keeps', async () => {
    vm.scene3dList = [ENTRY]
    await words(ENTRY.text)
    await pick()
    await vm.runGenerate()
    expect(post).not.toHaveBeenCalled()
    expect(things()).toEqual([])
    expect(vm.scene3dOpen.wanted).toBeUndefined()
  })

  it('opens the scene again that was made from the words, and splits other words', async () => {
    vi.mocked(keepScene).mockResolvedValue({ run_id: 'run_s', mesh: '/api/media/3d/run_s', still: '/s.png' })
    await words('a cow beside a tree')
    await pick()
    await vm.runGenerate()
    expect(post).toHaveBeenCalledTimes(1)
    await vm.keepScene3dModel(kept())
    vm.scene3dOpen = null
    await flushPromises()
    await vm.runGenerate()
    expect(post).toHaveBeenCalledTimes(1)
    expect(things()).toEqual([['/api/media/3d/run_s', undefined]])
    // Left once more, its card still knows the words.
    vi.mocked(keepScene).mockResolvedValue({ run_id: 'run_t', mesh: '/api/media/3d/run_t', still: '/t.png' })
    await vm.keepScene3dModel(kept({ src: '/api/media/3d/run_s' }))
    vm.scene3dOpen = null
    await flushPromises()
    await vm.runGenerate()
    expect(post).toHaveBeenCalledTimes(1)
    expect(things()).toEqual([['/api/media/3d/run_t', undefined]])
    vm.scene3dOpen = null
    vm.items.find((one: any) => one.text === 'a cow beside a tree').text = 'a goat'
    await flushPromises()
    await vm.runGenerate()
    expect(post).toHaveBeenCalledTimes(2)
    expect(vm.scene3dOpen.wanted.text).toBe('a goat')
  })

  it('opens with a picture and a video as they are: nothing is read and nothing is split', async () => {
    await picture()
    await video()
    await pick()
    expect(vm.canRun).toBe(true)
    expect([...vm.readMarkIds]).toEqual([])
    await vm.runGenerate()
    expect(things()).toEqual([['/api/media/image/run_0/0', 'image'], ['/api/media/video/run_v', 'video']])
    expect(post).not.toHaveBeenCalled()
    expect(asked).toEqual([])
    expect(vm.busy).toBe(false)
  })

  it('opens with a 3D model alone', async () => {
    await mesh()
    expect(vm.canRun).toBe(false)
    await pick()
    expect(vm.canRun).toBe(true)
    await vm.runGenerate()
    expect(things()).toEqual([['/api/media/3d/run_m', undefined]])
  })

  it('splits the words alone, and the picture stands beside their list', async () => {
    await picture()
    await words('a cow beside a tree')
    await pick()
    await vm.runGenerate()
    expect(post.mock.calls.map(([path, body]) => [path, body])).toEqual([['/api/flow/scene3d/split', { text: 'a cow beside a tree' }]])
    expect(things()).toEqual([['/api/media/image/run_0/0', 'image']])
    expect(vm.scene3dOpen.wanted).toEqual({ objects: [COW], text: 'a cow beside a tree' })
  })

  it('opens with the picture where the words name no object, and stays closed without one', async () => {
    post.mockResolvedValue({ objects: [] })
    await words('very quiet')
    await pick()
    await vm.runGenerate()
    expect(vm.scene3dOpen).toBeNull()
    await picture()
    await vm.runGenerate()
    expect(things()).toEqual([['/api/media/image/run_0/0', 'image']])
  })

  it('has a picture read as well where a perspective has no words to work on', async () => {
    const it = await picture()
    await pick()
    vm.bubbles.push({ id: 'b1', x: vm.zone.x, y: vm.zone.y, configId: 'bauhaus', configName: 'Bauhaus', context: '', zoneSeq: 1 })
    await flushPromises()
    expect(vm.zoneChain.length).toBe(1)
    expect([...vm.readMarkIds]).toEqual([it.id])
    await words('a cow')
    expect([...vm.readMarkIds]).toEqual([])
  })

  it('takes a video and a sound apart: the video stands in it, the sound is read', async () => {
    await video()
    const sound = await picture({ kind: 'audio', src: '/s.wav', runId: 'run_s', path: undefined, meta: undefined }, 20)
    vm.items.find((one: any) => one.kind === 'video').runId = 'run_v'
    await flushPromises()
    expect(vm.composition?.generate).toBeNull()
    await pick()
    expect(vm.composition).toBeNull()
    expect([...vm.readMarkIds]).toEqual([sound.id])
  })

  it('stays picked when a picture is brought', async () => {
    await pick()
    vm.onSketchUploaded({ image_id: 'i', image_path: '/i.png', preview_url: '/i' })
    expect(vm.manualModel).toBe('scene3d')
    vm.manualModel = 'trellis2_image_to_3d'
    vm.onSketchUploaded({ image_id: 'j', image_path: '/j.png', preview_url: '/j' })
    expect(vm.manualModel).toBeNull()
  })
})
