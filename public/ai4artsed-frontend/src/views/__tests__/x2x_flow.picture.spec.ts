/**
 * What the Flow hands to an image model that reads pictures: the picture of a
 * 3D object lying in the zone, where an image model was picked by hand, and the
 * seed a picture gets when it is handed over for the first time.
 *
 * Nothing here reaches a model or the server. The viewer of a 3D card draws on
 * WebGL, which jsdom has not got: `pictureOfMesh` stands in for it.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'

const taken = vi.hoisted(() => ({ view: 'front', pictures: 0, uploads: 0, safe: true }))
vi.mock('@google/model-viewer', () => ({}))
vi.mock('@/lib/meshPicture', () => ({
  meshView: () => taken.view,
  pictureOfMesh: async () => {
    taken.pictures += 1
    return new File(['x'], 'object_view.png', { type: 'image/png' })
  },
}))
vi.mock('@/composables/useMaterialIntake', async (original) => ({
  ...(await original<typeof import('@/composables/useMaterialIntake')>()),
  uploadCheckedImage: async () => {
    taken.uploads += 1
    return {
      up: { imageId: `m${taken.uploads}`, path: `/uploads/m${taken.uploads}.png`, servedUrl: `/m${taken.uploads}` },
      safety: { safe: taken.safe },
    }
  },
}))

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

const STANDARD = 123456789
const opened: string[] = []
/** The generation stream: it opens, and the run stays on it. */
class Stream {
  static CLOSED = 2
  readyState = 1
  onerror: (() => void) | null = null
  constructor(public url: string) { opened.push(url) }
  addEventListener() {}
  removeEventListener() {}
  close() {}
}

let w: VueWrapper<any>
let vm: any

beforeEach(async () => {
  setActivePinia(createPinia())
  Object.assign(taken, { view: 'front', pictures: 0, uploads: 0, safe: true })
  opened.length = 0
  vi.stubGlobal('EventSource', Stream)
  vi.stubGlobal('fetch', vi.fn(async () => ({
    ok: true, status: 200, headers: { get: () => 'application/json' },
    json: async () => ({}), text: async () => '{}',
  })))
  w = mount(X2X, { global: { plugins: [i18n] } })
  vm = w.vm
  await flushPromises()
})
afterEach(() => {
  w?.unmount()
  vi.unstubAllGlobals()
})

/** A 3D card with its centre in the middle of the zone. */
async function objectInZone() {
  const it = vm.addMesh('/api/media/3d/run_1', '/thumb.png', 'run_1', vm.zone.x - 140, vm.zone.y - 140)
  it.w = 280
  it.h = 280
  await flushPromises()
  return it
}

describe('a 3D object in the zone', () => {
  it('goes into no run while no image model is picked by hand', async () => {
    await objectInZone()
    expect(vm.effImageItems).toEqual([])
    expect(await vm.takeMeshPictures()).toBe(true)
    expect(taken.pictures).toBe(0)
  })

  it('is the picture of Flux 3 Multi once an image model is picked by hand', async () => {
    const it = await objectInZone()
    vm.manualMedium = 'image'
    vm.manualModel = 'flux3_multi'
    await flushPromises()
    expect(vm.effImageItems.map((i: any) => [i.id, i.kind])).toEqual([[it.id, 'image']])
    expect(vm.route).toMatchObject({ outputConfigId: 'flux3_multi', maxImages: 1, imageParam: 'multi' })

    expect(await vm.takeMeshPictures()).toBe(true)
    expect(vm.effImageItems[0]).toMatchObject({ path: '/uploads/m1.png', runId: undefined })
    expect(vm.busy).toBe(false)
  })

  it('keeps its picture while it is not turned, and gets a new one when it is', async () => {
    await objectInZone()
    vm.manualMedium = 'image'
    await flushPromises()
    await vm.takeMeshPictures()
    const before = vm.ringSig
    await vm.takeMeshPictures()
    expect(taken.pictures).toBe(1)
    expect(vm.ringSig).toBe(before)

    taken.view = 'from above'
    await vm.takeMeshPictures()
    expect(taken.pictures).toBe(2)
    expect(vm.effImageItems[0].path).toBe('/uploads/m2.png')
    expect(vm.ringSig).not.toBe(before)
  })

  it('gets a new picture once the server no longer has the old one', async () => {
    await objectInZone()
    vm.manualMedium = 'image'
    await flushPromises()
    await vm.takeMeshPictures()
    vi.stubGlobal('fetch', vi.fn(async () => ({ ok: false, status: 404, json: async () => ({}), text: async () => '' })))
    expect(await vm.takeMeshPictures()).toBe(true)
    expect(taken.pictures).toBe(2)
    expect(vm.effImageItems[0].path).toBe('/uploads/m2.png')
  })

  it.each([
    ['another medium is picked', () => { vm.manualMedium = 'audio' }],
    ['the object leaves the zone', () => { vm.items.find((i: any) => i.kind === '3d').x += 5000 }],
  ])('ends the run as stopped where, meanwhile, %s', async (_, change) => {
    await objectInZone()
    vm.manualMedium = 'image'
    await flushPromises()
    const asked = vm.takeMeshPictures()
    change()
    expect(await asked).toBe(false)
    expect(vm.genStopped).toBe(true)
    expect(vm.busy).toBe(false)
  })

  it('lets a stop end the run while the stop still waits for its answer', async () => {
    await objectInZone()
    vm.manualMedium = 'image'
    await flushPromises()
    const asked = vm.takeMeshPictures()
    let answer = (_: unknown) => {}
    vi.stubGlobal('fetch', vi.fn(() => new Promise((done) => { answer = done })))
    const stopping = vm.abortGeneration()
    expect(await asked).toBe(false)
    expect(vm.busy).toBe(true)
    answer({ ok: true, status: 200, json: async () => ({}), text: async () => '{}' })
    await stopping
    expect(vm.genStopped).toBe(true)
    expect(vm.busy).toBe(false)
  })

  it('ends the run where the picture is refused', async () => {
    await objectInZone()
    vm.manualMedium = 'image'
    taken.safe = false
    await flushPromises()
    expect(await vm.takeMeshPictures()).toBe(false)
    expect(vm.effImageItems[0].path).toBeUndefined()
    expect(vm.busy).toBe(false)
  })
})

describe('the seed of a run that makes a picture from pictures', () => {
  /** What finishRun put into the books before the stream opened. */
  function go(words: string, cfg: string, pictures: Record<string, string>) {
    void vm.finishRun(words, cfg, pictures, words, '', null, vm.beginRun(), vm.originNow())
    return vm.currentSeed as number
  }

  it('is a new one for a picture handed over for the first time, and stays while only the words change', () => {
    vi.spyOn(Math, 'random').mockReturnValueOnce(0.25).mockReturnValueOnce(0.5).mockReturnValue(0.75)
    expect(go('a garden', 'flux3', {})).toBe(STANDARD)
    const first = go('make it night', 'flux3_multi', { input_image1: 'garden.png' })
    expect(first).toBe(Math.floor(0.25 * 2147483647))
    expect(go('make it a comic', 'flux3_multi', { input_image1: 'garden.png' })).toBe(first)
    expect(go('make it a comic', 'flux3_multi', { input_image1: 'comic.png' })).toBe(Math.floor(0.5 * 2147483647))
  })

  it('leaves the first run from words on the platform seed', () => {
    expect(go('a house', 'sd35_large', {})).toBe(STANDARD)
    expect(go('a house by the sea', 'sd35_large', {})).toBe(STANDARD)
  })
})

describe('the bar of a card', () => {
  it('names the medium of every card, and leaves a looked-up source to its mark', async () => {
    const kinds = ['image', 'audio', 'video', '3d', 'code', 'source']
    vm.$.setupState.items = kinds.map((kind, i) => ({
      id: `k${i}`, kind, x: 0, y: 0, w: 200, h: 100, src: '/x', text: '',
      ...(kind === 'source' ? { source: { term: 'Mira' } } : {}),
    }))
    await flushPromises()
    const said = kinds.map(kind => {
      const name = w.find(`.asm-item[class~="${kind}"] .asm-type`)
      return name.exists() ? name.text() : ''
    })
    const word = (key: string) => i18n.global.t(`x2xFlow.${key}`)
    expect(said).toEqual([word('mImage'), word('mSound'), word('mVideo'), word('m3d'), word('mCode'), ''])
  })
})
