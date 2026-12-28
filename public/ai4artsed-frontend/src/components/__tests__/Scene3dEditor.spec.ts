/**
 * The 3D window (components/Scene3dEditor.vue) around a stage that draws
 * nothing: what leaves with a message, and what a change takes back.
 */
/* eslint-disable @typescript-eslint/no-explicit-any -- the mocks stand in for untyped parts */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { nextTick } from 'vue'
import { createPinia } from 'pinia'
import i18n from '@/i18n'
import { RunAbortedError } from '@/services/directRun'

const post = vi.hoisted(() => vi.fn())
vi.mock('@/composables/useLabRun', async (original) => ({ ...(await original<object>()), apiPost: post }))
vi.mock('@/composables/useModelRegister', async (original) => ({
  ...(await original<object>()),
  configuredModel: () => 'some/model', registerLoaded: () => Promise.resolve(), useModelRegister: () => ({}),
}))

/* A stage whose state is a list of words. */
const stand = vi.hoisted(() => ({
  words: [] as string[], acts: [] as any[], events: null as any, opened: null as null | (() => void),
  /** The cards of the table the stage was asked to open. */
  cardsAsked: [] as any[],
  built: null as any, tool: '', zoomed: 0, asked: null as any, at: undefined as any, marked: null as any, rolling: true,
  /** Scenes the window left, by address: what stands in them and the cards they were made of. */
  scenes: {} as Record<string, { from: string[]; things: string[] }>,
  /** What was handed to the table on leaving, and whether the next hand-over fails. */
  models: [] as any[], keepFails: '' as string,
  /** What went into the favourites. */
  stars: [] as any[], shifting: false, render: null as any, solid: true, slid: null as any,
  /** How far a hand has moved what is measured. */
  moved: 1,
  ground: 'plain_floor', grounds: [] as any[], leftWith: null as any, light: null as any,
  /** The camera: its focal length, the views it travels through, where it went,
   *  and the videos laid on the table. */
  lens: 40, stops: [] as any[], seconds: 8, went: null as any, films: [] as any[],
  /** What the table does with a video, where it does not take it at once. */
  sending: null as null | ((signal: AbortSignal) => Promise<void>),
}))
const get = vi.hoisted(() => vi.fn())
vi.mock('axios', async (original) => {
  const { default: axios, ...rest } = await original<any>()
  return { ...rest, default: Object.assign(Object.create(axios), { get }) }
})
vi.mock('@/composables/useLazyMedia', () => ({ vLazyMedia: {} }))
const blend = vi.hoisted(() => vi.fn())
vi.mock('@/services/scene3dFiles', () => ({ blendFile: blend }))
const saved = vi.hoisted(() => vi.fn(() => ''))
vi.mock('@/lib/downloadMedia', async (original) => ({ ...(await original<object>()), downloadBlob: saved }))
vi.mock('@/composables/useScene3dStage', () => {
  const piece = (title: string) => ({ id: '1', title, origin: 'here', thing: null, parts: [], object: {} })
  return {
    PieceGone: class extends Error {},
    createScene3dStage: (...args: any[]) => {
      stand.events = args[3]
      return {
        add: async (what: any) => { stand.words.push(what.title); return piece(what.title) },
        bring: async (what: any) => {
          if (what.title === 'Lost') throw Object.assign(new Error('404'), { response: { status: 404 } })
          if (what.title === 'Away') throw new Error('no line')
          return () => { stand.words.push(what.title); return piece(what.title) }
        },
        openCard: async (what: any) => {
          stand.cardsAsked.push(what)
          if (what.url === '/gone.glb') throw new Error('404')
          const scene = stand.scenes[what.url]
          return {
            ...(scene ? { about: { from: scene.from } } : {}),
            place: () => (scene?.things ?? [what.title]).map((title) => { stand.words.push(title); return piece(title) }),
          }
        },
        model: async (about: any, some?: any[]) => ((stand.leftWith = about), stand.words.length ? { mesh: new Blob(['glTF']), names: some?.map((p) => p.title) ?? [...stand.words], about } : null),
        hasOwn: () => true,
        picture: async (of?: any[]) => Object.assign(new Blob(['jpeg']), { of: of?.map((p) => p.title) }), goBack() {},
        setShifting: (on: boolean) => { stand.shifting = on },
        find: (id: string) => ({ ...piece(id), id }),
        duplicate: (one: any, title: string) => { stand.words.push(title); return { ...one, id: `${one.id}+`, title } },
        surround: (sets: any[][], base: any) => { stand.acts.push({ do: 'surround', sets: sets.length, base: base.id }) },
        face: (some: any[], to: any) => { stand.acts.push({ do: 'face', id: some[0].id, to: to.id }) },
        open: (what: any) => new Promise((go) => {
          stand.asked = what
          stand.opened = () => go((at: any) => {
            stand.at = at
            return (stand.scenes[what.url]?.things ?? [what.title]).map((title) => { stand.words.push(title); return piece(title) })
          })
        }),
        spotAt: () => ({ x: 1, y: 0, z: 2 }), mark: (at: any) => { stand.marked = at },
        films: () => ({ there: true, rolling: stand.rolling }),
        roll: (on: boolean) => { stand.rolling = on; stand.events.changed() },
        capture: () => [stand.ground, ...stand.words],
        restore: ([ground, ...was]: string[]) => { stand.ground = ground!; stand.words = was; stand.events.changed() },
        measure: () => ({ moved: stand.moved, turned: 0, grown: [1, 1, 1] }),
        light: () => ({ direction: 0, height: 0 }),
        lens: () => stand.lens, setLens: (mm: number) => { stand.lens = mm },
        travel: () => ({ stops: [...stand.stops], seconds: stand.seconds }),
        setTravel: (to: any) => { stand.stops = [...to.stops]; stand.seconds = to.seconds },
        stopHere: () => ({ at: [0, 1, 5], target: [0, 0, 0], lens: stand.lens }), goTo: (stop: any) => { stand.went = stop },
        play: async () => {},
        film: async (_: AbortSignal, progress: (share: number) => void) => { progress(0.5); return { blob: new Blob(['mp4']), ending: 'mp4' } },
        describe: () => ({ things: stand.words }),
        released: () => Promise.resolve(),
        viewer: () => ({ right: [1, 0], toward: [0, 1] }),
        list: () => stand.words.map((title) => piece(title)), seen: () => 'the view', selectAll() {}, setSeveral() {}, setSteps() {}, setOwnAxes() {}, setSolid: (on: boolean) => { stand.solid = on }, slide: (...far: number[]) => { stand.slid = far }, abandon: () => false, look() {},
        build: (what: any) => { stand.built = what; return () => { stand.words.push(what.title); stand.events.changed(); return piece(what.title) } },
        carryOut: (act: any) => { stand.acts.push(act); if (act.do !== 'light') stand.words.push(act.do); return [piece('Card')] },
        zoom: (times: number) => { stand.zoomed = times },
        lineUp() {}, show() {}, letGo() {}, select: (some: any[]) => stand.events.selected(some), setTool: (tool: string) => { stand.tool = tool }, setLight: (to: any) => { stand.light = { ...to } }, dispose() {}, ground: () => stand.ground,
        openGround: async (ground: any) => {
          stand.grounds.push(ground)
          return () => { stand.ground = ground.id; stand.events.changed() }
        },
      }
    },
  }
})

import Scene3dEditor from '../Scene3dEditor.vue'
import { FAVORITE_DT } from '@/composables/useMaterialIntake'
import { useFavoritesStore } from '@/stores/favorites'
import { ownThing } from '@/lib/scene3dFavorites'

let wrapper: VueWrapper
const page = () => document.body
const field = () => page().querySelector<HTMLElement>('.s3d-input textarea, .s3d-input [contenteditable]')!

beforeEach(async () => {
  ;(i18n.global.locale as unknown as { value: string }).value = 'en'
  stand.words = []
  stand.cardsAsked = []
  stand.acts = []
  stand.models = []
  stand.stars = []
  stand.scenes = {}
  stand.keepFails = ''
  stand.moved = 1
  stand.ground = 'plain_floor'
  stand.grounds = []
  stand.lens = 40
  stand.stops = []
  stand.seconds = 8
  stand.went = null
  stand.films = []
  stand.sending = null
  post.mockReset()
  blend.mockReset()
  saved.mockClear()
  stand.render = async () => '/rendered.jpg'
  vi.stubGlobal('fetch', vi.fn(async () => ({
    ok: true, status: 200,
    json: async () => ({ blender: true, things: [{
      id: 'wooden_ladder', folder: 'tools/garden', url: '/l.gltf', thumb: '/l.webp', source: 'S', license: 'CC0', authors: ['A'],
      parts: [['steps_1', 'steps'], ['leg_1', 'frame'], ['leg_2', 'frame']], long: 2, turn: null,
      title: null, page: 'https://s/wooden_ladder', reduced: false,
    }, {
      id: 'cow_brown', folder: 'animals/mammals', url: '/c.glb', thumb: '/c.webp', source: 'S', license: 'CC BY 4.0', authors: ['B'],
      parts: [], long: null, turn: null, title: 'Kuh', page: 'https://s/kuh', reduced: true,
    }, {
      id: 'ground_sand', folder: 'ground', url: '/sand', thumb: '/s.webp', source: 'S', license: 'CC0', authors: ['R'],
      parts: [], long: null, turn: null, title: null, page: 'https://s/sand', reduced: false, ground: { tile: 1.5, loose: true, colour: '#a69670' },
    }] }),
  })))
  await open()
})
const CARD = { src: '/a.glb', prompt: '猫'.repeat(35) + '😀 and more', madeBy: 'M' }
async function open(scenes: any[] = [], things = [CARD], ownThings: any[] = [], more: object = {}) {
  wrapper = mount(Scene3dEditor, {
    attachTo: document.body,
    props: {
      generator: null, list: [], ...more,
      things, scenes, ownThings, nameOfConfig: (id: string) => `<${id}>`, takePicture: async () => true,
      renderPicture: (scene: any, signal: AbortSignal) => stand.render(scene, signal),
      keepModel: async (kept: any) => {
        if (stand.keepFails) throw new Error(stand.keepFails)
        stand.models.push(kept)
      },
      keepObject: async (kept: any) => {
        if (stand.keepFails) throw new Error(stand.keepFails)
        stand.stars.push(kept)
      },
      takeFilm: async (film: any, signal: AbortSignal) => {
        await stand.sending?.(signal)
        stand.films.push(film)
      },
    },
    global: { plugins: [i18n, createPinia()], stubs: { transition: true } },
  })
  await flushPromises()
}
const kept = () => stand.models
afterEach(() => {
  wrapper.unmount()
  vi.unstubAllGlobals()
})

async function say(text: string) {
  const el = field()
  if (el instanceof HTMLTextAreaElement) el.value = text
  else el.textContent = text
  el.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
  page().querySelector<HTMLElement>('.s3d-line .fl-run')!.click()
  await flushPromises()
}

describe('the 3D window', () => {
  it('sends the message at a press on the trigger', async () => {
    post.mockResolvedValue({ change: null, reply: 'Which one?' })
    await say('A drawer, please.')
    expect(post).toHaveBeenCalledTimes(1)
    expect(post.mock.calls[0]![1]).toMatchObject({ message: 'A drawer, please.', selected: [] })
    expect(page().textContent).toContain('Which one?')
  })

  it('calls a card by whole characters', () => {
    expect(stand.words[0]).toBe('猫'.repeat(35) + '😀 …')
  })

  it('takes back what a message changed and leaves what a hand did while the file opened', async () => {
    post.mockResolvedValue({ change: { do: 'add', what: 'wooden_ladder' }, reply: '' })
    await say('I need a ladder.')
    const before = [...stand.words]
    stand.words.push('moved by hand')
    stand.events.handled([{ id: '1', title: 'Card', thing: null }], before)
    stand.opened!()
    await flushPromises()
    expect(stand.words.slice(1)).toEqual(['moved by hand', 'Stepladder'])
    const entries = [...page().querySelectorAll<HTMLElement>('.s3d-change')]
    expect(entries).toHaveLength(2)
    entries[1]!.querySelector('button')!.click()
    expect(stand.words.slice(1)).toEqual(['moved by hand'])
  })

  it('brings in what the model built, with who built it and out of which words', async () => {
    post.mockResolvedValue({
      change: { do: 'build', name: 'Globe', parts: [{ name: 'Foot', look: { color: '#000000' }, solids: [] }] },
      reply: 'The desk is still to come.', model_used: 'some/model',
    })
    await say('A globe in a study.')
    expect(stand.words.slice(1)).toEqual(['Globe'])
    expect(stand.built.origin).toMatch(/some\/model|model/)
    expect(stand.built.origin).toContain('A globe in a study.')
    expect(page().querySelector('.s3d-change')!.textContent).toContain('newly built')
    expect(page().textContent).toContain('The desk is still to come.')
  })

  const press = (key: string, more: KeyboardEventInit = {}, on: EventTarget = page()) => {
    const e = new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true, ...more })
    on.dispatchEvent(e)
    return e
  }
  const card = { id: '1', title: 'Card', origin: '', thing: null, parts: [], object: {} }

  const button = (label: string) => page().querySelector<HTMLButtonElement>(`.s3d button[aria-label="${label}"]`)!

  describe('the list of objects', () => {
    const object = (name: string, more: object = {}) => ({ name, what: `A ${name}.`, size: [1, 1, 1], count: 1, library: null, ...more })
    const PART = { name: 'Foot', look: { color: '#000000' }, solids: [] }
    const listed = (objects: any[], more: object = {}) => {
      wrapper.unmount()
      stand.words = []
      return open([], [], [], { wanted: { objects, text: 'A study.' }, ...more })
    }
    const go = async (n: number) => { page().querySelectorAll<HTMLElement>('.s3w-go')[n]!.click(); await flushPromises() }

    it('opens with what the prompt was split into, and makes none of it unasked', async () => {
      await listed([object('Ladder', { library: 'wooden_ladder' }), object('Globe')])
      expect(page().querySelector('.s3d-panel h2')!.textContent).toBe('Build list')
      expect([...page().querySelectorAll<HTMLInputElement>('.s3w-line input')].map((field) => field.value)).toEqual(['Ladder', 'Globe'])
      expect([...page().querySelectorAll<HTMLSelectElement>('.s3w select')].map((field) => field.value)).toEqual(['wooden_ladder', '*built'])
      expect([stand.words, post.mock.calls]).toEqual([[], []])
    })

    it('goes back to the table when the window closes before any of it is there', async () => {
      await listed([object('Globe', { count: 2 })])
      // The first one closes the panel.
      press('Escape')
      press('Escape')
      await flushPromises()
      expect(wrapper.emitted('close')).toHaveLength(1)
      expect(kept()).toEqual([])
      const [list] = wrapper.emitted('update:list')!.at(-1)! as any[]
      expect(list).toMatchObject([{ name: 'Globe', count: 2, made: [] }])
      wrapper.unmount()
      await open([], [], [], { list })
      expect([...page().querySelectorAll<HTMLInputElement>('.s3w-line input')].map((field) => field.value)).toEqual(['Globe'])
    })

    it('makes the objects, each as a change that can be taken back', async () => {
      await listed([object('Ladder', { library: 'wooden_ladder' }), object('Globe', { on: 1, count: 2 })])
      let built = (_: object) => {}
      post.mockReturnValue(new Promise((go) => { built = go }))
      page().querySelector<HTMLElement>('.s3w-all')!.click()
      await flushPromises()
      expect([stand.asked.title, post.mock.calls.length, stand.words]).toEqual(['Ladder', 1, []])
      stand.opened!()
      await flushPromises()
      built({ parts: [PART], model_used: 'some/model' })
      await flushPromises()
      expect(post.mock.calls).toHaveLength(1)
      expect(post.mock.calls[0]![0]).toBe('/api/flow/scene3d/make')
      expect(post.mock.calls[0]![1]).toEqual({ name: 'Globe', what: 'A Globe.', size: [1, 1, 1], text: 'A study.', others: ['Ladder'] })
      expect(stand.built).toMatchObject({ title: 'Globe', parts: [PART] })
      expect(stand.words.slice(0, 3)).toEqual(['Ladder', 'Globe', 'Globe 2'])
      expect([...page().querySelectorAll('.s3d-change b')].map((b) => b.textContent)).toEqual(['Ladder', 'Globe, Globe 2'])
    })

    it('brings in what the library holds while the model is still building what stands before it', async () => {
      await listed([object('Table'), object('Ladder', { library: 'wooden_ladder', on: 1 })])
      stand.moved = 0
      let built = (_: object) => {}
      post.mockReturnValue(new Promise((go) => { built = go }))
      page().querySelector<HTMLElement>('.s3w-all')!.click()
      await flushPromises()
      stand.opened!()
      await flushPromises()
      expect([stand.words, stand.acts]).toEqual([['Ladder'], []])
      expect(page().querySelectorAll('.s3w-go.running')).toHaveLength(1)
      built({ parts: [PART], model_used: 'some/model' })
      await flushPromises()
      // Now that the table is there, the ladder goes onto it.
      expect(stand.words).toContain('Table')
      expect(stand.acts).toEqual([{ do: 'put_on', id: ['1'], on: '1' }])
      expect(page().querySelectorAll('.s3d-change')).toHaveLength(2)
    })

    it('leaves a thing where a hand has put it, when what it belongs to comes in later', async () => {
      await listed([object('Table'), object('Ladder', { library: 'wooden_ladder', on: 1 })])
      let built = (_: object) => {}
      post.mockReturnValue(new Promise((go) => { built = go }))
      page().querySelector<HTMLElement>('.s3w-all')!.click()
      await flushPromises()
      stand.opened!()
      await flushPromises()
      built({ parts: [PART], model_used: 'some/model' })
      await flushPromises()
      expect([stand.words, stand.acts]).toEqual([['Ladder', 'Table'], []])
    })

    it('says what did not come about, and brings in the rest', async () => {
      await listed([object('Globe'), object('Lamp'), object('Ladder', { library: 'wooden_ladder' })])
      post.mockRejectedValue(Object.assign(new Error('x'), { response: { status: 502, data: { error: 'no model' } } }))
      page().querySelector<HTMLElement>('.s3w-all')!.click()
      await flushPromises()
      expect(post).toHaveBeenCalledTimes(2)
      expect(page().querySelector('.s3d-failure')!.textContent).toContain('“Globe, Lamp” did not come about')
      stand.opened!()
      await flushPromises()
      expect(stand.words).toEqual(['Ladder'])
    })

    it('has a single object generated where that is chosen', async () => {
      const make = vi.fn(async () => '/globe.glb')
      await listed([object('Globe', { size: [0.3, 0.5, 0.2] })], { generator: { model: 'Maker', make } })
      const from = page().querySelector<HTMLSelectElement>('.s3w select')!
      from.value = '*generated'
      from.dispatchEvent(new Event('change', { bubbles: true }))
      await go(0)
      expect(make.mock.calls[0]).toEqual(['Globe: A Globe.', expect.any(AbortSignal)])
      expect(stand.asked).toMatchObject({ url: '/globe.glb', title: 'Globe', long: 0.5 })
      stand.opened!()
      await flushPromises()
      expect(page().querySelector('.s3d-change')!.textContent).toContain('generated · Maker')
    })

    it('covers the floor with a ground, which is there while it lies there', async () => {
      await listed([object('Sand', { library: 'ground_sand' }), object('Ladder', { library: 'wooden_ladder' })])
      await go(0)
      expect(stand.grounds).toEqual([{ id: 'ground_sand', url: expect.stringMatching(/\/sand$/), tile: 1.5, loose: true, colour: '#a69670' }])
      expect([stand.ground, stand.words]).toEqual(['ground_sand', []])
      expect(page().querySelectorAll('.s3w li.there')).toHaveLength(1)
      expect(page().querySelector('.s3d-change')!.textContent).toContain('as the ground · S · R · CC0')
      press('z', { ctrlKey: true })
      await flushPromises()
      expect(stand.ground).toBe('plain_floor')
      expect(page().querySelectorAll('.s3w li.there')).toHaveLength(0)
    })

    it('puts a message that names several objects onto the list', async () => {
      post.mockResolvedValueOnce({ change: { do: 'list' }, reply: '' })
        .mockResolvedValueOnce({ objects: [object('Globe'), object('Lamp')] })
      await say('A globe and a lamp.')
      expect(post.mock.calls[1]![0]).toBe('/api/flow/scene3d/split')
      expect(post.mock.calls[1]![1].text).toBe('A globe and a lamp.')
      expect(page().querySelectorAll('.s3w li')).toHaveLength(2)
      expect(page().textContent).toContain('On the build list: Globe, Lamp')
      // What waits on the list is not asked for a second time.
      post.mockResolvedValueOnce({ change: { do: 'list' }, reply: '' }).mockResolvedValueOnce({ objects: [] })
      await say('A globe and a lamp.')
      expect(post.mock.calls[3]![1].there).toEqual(expect.arrayContaining(['Globe', 'Lamp']))
      expect(page().querySelectorAll('.s3w li')).toHaveLength(2)
      expect(page().textContent).toContain('is in the scene or on the build list already')
      expect(page().querySelectorAll('.s3d-change')).toHaveLength(0)
    })
  })

  it('lays a ground where the dialogue asks for one, and leaves with it and with the light', async () => {
    post.mockResolvedValue({ change: { do: 'add', what: 'ground_sand' }, reply: '' })
    await say('Put it on sand.')
    expect([stand.ground, stand.acts]).toEqual(['ground_sand', []])
    press('Escape')
    await flushPromises()
    expect(stand.models.at(-1) && stand.leftWith).toMatchObject({ ground: 'ground_sand', light: { direction: 0, height: 0 } })
  })

  it('sets the sun and the clouds by hand, each pull one line', async () => {
    button('Light').click()
    await flushPromises()
    const pulls = [...page().querySelectorAll<HTMLInputElement>('.s3d-light input')]
    expect([...page().querySelectorAll('.s3d-light label')].map((one) => one.textContent!.trim())).toEqual(['Direction', 'Height', 'Cloud cover'])
    for (const value of ['20', '60']) { pulls[2]!.value = value; pulls[2]!.dispatchEvent(new Event('input')) }
    pulls[2]!.dispatchEvent(new Event('change'))
    await flushPromises()
    expect(stand.light).toEqual({ direction: 0, height: 0, cloud: 60 })
    expect([...page().querySelectorAll('.s3d-change')].map((one) => one.textContent)).toEqual([expect.stringContaining('cloud cover 60 %')])
  })

  it('keeps views for the camera to travel through, each one a line, and leaves with them', async () => {
    button('Camera').click()
    await flushPromises()
    const act = (named: string) => [...page().querySelectorAll<HTMLButtonElement>('.s3c-act')].find((one) => one.textContent!.trim() === named)!
    expect(act('Play').disabled).toBe(true)
    act('Keep this view').click()
    const [focal] = page().querySelectorAll<HTMLInputElement>('.s3c-slider input')
    focal!.value = '1000'
    focal!.dispatchEvent(new Event('input'))
    await flushPromises()
    expect(stand.lens).toBe(200)
    expect(page().querySelector('.s3c-slider')!.textContent).toContain('200 mm')
    act('Keep this view').click()
    await flushPromises()
    const views = () => [...page().querySelectorAll('.s3c-name')].map((one) => `${one.firstChild!.textContent!.trim()} · ${one.querySelector('span')!.textContent}`)
    expect(views()).toEqual(['View 1 · 40 mm', 'View 2 · 200 mm'])
    page().querySelectorAll<HTMLButtonElement>('.s3c-name')[0]!.click()
    expect(stand.went).toMatchObject({ lens: 40 })
    const seconds = page().querySelectorAll<HTMLInputElement>('.s3c-slider input')[1]!
    for (const value of ['12', '20']) { seconds.value = value; seconds.dispatchEvent(new Event('input')) }
    seconds.dispatchEvent(new Event('change'))
    page().querySelectorAll<HTMLButtonElement>('.s3c-strike')[0]!.click()
    await flushPromises()
    expect(views()).toEqual(['View 1 · 200 mm'])
    expect([...page().querySelectorAll('.s3d-change')].map((one) => one.textContent)).toEqual([
      expect.stringContaining('view 1 kept, 40 mm'), expect.stringContaining('view 2 kept, 200 mm'),
      expect.stringContaining('duration 20 s'), expect.stringContaining('view 1 removed'),
    ])
    press('Escape')
    press('Escape')
    await flushPromises()
    expect(stand.leftWith.camera).toEqual({ lens: 200, travel: { stops: [{ at: [0, 1, 5], target: [0, 0, 0], lens: 200 }], seconds: 20 } })
  })

  it('lays the travel on the table as a video, and saves nothing on this device', async () => {
    button('Camera').click()
    await flushPromises()
    const act = (named: string) => [...page().querySelectorAll<HTMLButtonElement>('.s3c-act')].find((one) => one.textContent!.trim() === named)!
    act('Keep this view').click()
    act('Keep this view').click()
    await flushPromises()
    act('Save as video').click()
    await flushPromises()
    expect(stand.films).toEqual([{ video: expect.any(Blob), ending: 'mp4', names: expect.any(Array), own: true }])
    expect(saved).not.toHaveBeenCalled()
  })

  /** The table as it takes a video or a picture: it ends with its signal. */
  const until = (signal: AbortSignal) => new Promise<never>((_, stopped) => {
    signal.addEventListener('abort', () => stopped(new RunAbortedError()))
  })

  it('stops a video that is on its way to the table, by its button, and says no failure', async () => {
    let sent!: AbortSignal
    stand.sending = (signal) => { sent = signal; return until(signal) }
    button('Camera').click()
    await flushPromises()
    const act = (named: string) => [...page().querySelectorAll<HTMLButtonElement>('.s3c-act')].find((one) => one.textContent!.trim() === named)!
    act('Keep this view').click()
    act('Keep this view').click()
    await flushPromises()
    act('Save as video').click()
    await flushPromises()
    expect(page().querySelector('.s3c [role="status"]')!.textContent).toBe('Upload and check')
    act('Cancel').click()
    await flushPromises()
    expect(sent.aborted).toBe(true)
    expect(stand.films).toEqual([])
    expect(page().querySelector('.s3d-failure')).toBeNull()
    expect(act('Save as video').disabled).toBe(false)
  })

  it('lets a video that is on its way arrive on Escape and when the window closes', async () => {
    let sent!: AbortSignal
    let arrives!: () => void
    stand.sending = (signal) => { sent = signal; return new Promise((go) => { arrives = go }) }
    button('Camera').click()
    await flushPromises()
    const act = (named: string) => [...page().querySelectorAll<HTMLButtonElement>('.s3c-act')].find((one) => one.textContent!.trim() === named)!
    act('Keep this view').click()
    act('Keep this view').click()
    await flushPromises()
    act('Save as video').click()
    await flushPromises()
    press('Escape')
    expect(sent.aborted).toBe(false)
    wrapper.unmount()
    expect(sent.aborted).toBe(false)
    arrives()
    await flushPromises()
    expect(stand.films).toHaveLength(1)
  })

  it('answers to the keys of a 3D program, and to none while somebody writes', async () => {
    press('r')
    expect(stand.tool).toBe('rotate')
    press('s', {}, field())
    expect(stand.tool).toBe('rotate')
    press('+')
    expect(stand.zoomed).toBeLessThan(1)
    stand.events.selected([card])
    press('Delete')
    await flushPromises()
    expect(stand.words.slice(1)).toEqual(['remove'])
    press('z', { ctrlKey: true })
    expect(stand.words.slice(1)).toEqual([])
    press('z', { ctrlKey: true, shiftKey: true })
    expect(stand.words.slice(1)).toEqual(['remove'])
  })

  it('keeps the object that is selected, or that the selected part belongs to, under the star', async () => {
    expect(button('Keep').disabled).toBe(true)
    stand.events.selected([{ ...card, id: '1.2', title: 'Seat', thing: { ...card, title: 'Chair' } }])
    await flushPromises()
    button('Keep').click()
    await flushPromises()
    expect(stand.stars).toHaveLength(1)
    expect([stand.stars[0].names, stand.stars[0].still.of]).toEqual([['Chair'], ['Chair']])
    expect(button('Keep').getAttribute('aria-pressed')).toBe('true')
    // The same once more is no second favourite; after a change it is one.
    button('Keep').click()
    await flushPromises()
    expect(stand.stars).toHaveLength(1)
    stand.events.changed()
    await flushPromises()
    expect(button('Keep').getAttribute('aria-pressed')).toBe('false')
    stand.keepFails = 'no room'
    button('Keep').click()
    await flushPromises()
    expect(page().querySelector('.s3d-failure')!.textContent).toBe('“Chair” was not added to the favorites: no room')
  })

  it('shifts the view with the hand until a tool is taken', async () => {
    button('Shift the view').click()
    await flushPromises()
    expect([stand.shifting, button('Shift the view').getAttribute('aria-pressed')]).toEqual([true, 'true'])
    press('r')
    expect(stand.shifting).toBe(false)
  })

  it('counts a row of presses on the arrows as one change', async () => {
    stand.events.selected([card])
    press('ArrowLeft')
    press('ArrowLeft', { repeat: true })
    expect(stand.acts.map((a) => a.by)).toEqual([[-0.01, 0, 0], [-0.01, 0, 0]])
    expect(page().querySelectorAll('.s3d-change')).toHaveLength(0)
    page().querySelector('canvas')!.dispatchEvent(new Event('pointerdown', { bubbles: true }))
    await flushPromises()
    expect(page().querySelectorAll('.s3d-change')).toHaveLength(1)
  })

  it('lets go of the selection with Escape before it closes', async () => {
    stand.events.selected([card])
    await flushPromises()
    press('Escape')
    await flushPromises()
    expect(page().querySelector('.s3d-about')).toBeNull()
    expect(wrapper.emitted('close')).toBeUndefined()
    press('Escape')
    await flushPromises()
    expect(wrapper.emitted('close')).toHaveLength(1)
  })

  it('leaves the scene as one model when it closes, and nothing where nothing was changed', async () => {
    press('Escape')
    await flushPromises()
    expect(wrapper.emitted('close')).toHaveLength(1)
    expect(kept()).toEqual([])
    stand.events.selected([card])
    press('Delete')
    // What was removed is no longer selected, as the stage settles it.
    stand.events.selected([])
    await flushPromises()
    expect(kept()).toEqual([])
    press('Escape')
    await flushPromises()
    expect(wrapper.emitted('close')).toHaveLength(2)
    expect(kept()).toHaveLength(1)
    expect(kept()[0]).toMatchObject({ names: [stand.words[0], 'remove'], replaces: {} })
    expect(kept()[0].still).toBeInstanceOf(Blob)
  })

  it('says what kept the scene from the table, and tries again on the next close', async () => {
    stand.events.selected([card])
    press('Delete')
    // What was removed is no longer selected, as the stage settles it.
    stand.events.selected([])
    await flushPromises()
    stand.keepFails = 'the server is away'
    press('Escape')
    await flushPromises()
    expect(wrapper.emitted('close')).toBeUndefined()
    expect(page().querySelector('.s3d-failure')!.textContent).toContain('the server is away')
    stand.keepFails = ''
    press('Escape')
    await flushPromises()
    expect(wrapper.emitted('close')).toHaveLength(1)
    expect(kept()).toHaveLength(1)
  })

  it('opens a scene it left as what stood in it, and takes its place when it closes', async () => {
    wrapper.unmount()
    stand.words = []
    stand.scenes = { '/s.glb': { from: ['/a.glb'], things: ['Desk', 'Dog'] } }
    await open([], [
      CARD, { src: '/s.glb', prompt: 's', madeBy: '' }, { src: '/c.glb', prompt: 'c', madeBy: '' },
      { src: '/gone.glb', prompt: 'gone', madeBy: '' },
    ])
    // The scene first; the card it was made of is in it already.
    expect(stand.words).toEqual(['Desk', 'Dog', 'c'])
    expect(page().querySelector('.s3d-failure')!.textContent).toContain('gone')
    stand.events.selected([card])
    press('Delete')
    // What was removed is no longer selected, as the stage settles it.
    stand.events.selected([])
    await flushPromises()
    press('Escape')
    await flushPromises()
    expect(kept()[0]).toMatchObject({ names: ['Desk', 'Dog', 'c', 'remove'], replaces: { src: '/s.glb' } })
    expect(kept()[0].mesh).toBeInstanceOf(Blob)
  })

  it('opens a kept scene as it was, with what lies beside it and was not in it', async () => {
    wrapper.unmount()
    stand.words = []
    const scene = { id: 's', from: ['/a.glb'], things: [{ title: 'Globe' }, { title: 'Lost' }, { title: 'Away' }], light: {}, view: {} }
    const other = { id: 'o', from: ['/b.glb'], things: [{ title: 'Globe' }], light: {}, view: {} }
    await open([scene, other], [CARD, { src: '/b.glb', prompt: 'b', madeBy: '' }, { src: '/c.glb', prompt: 'c', madeBy: '' }])
    expect(stand.words).toEqual(['Globe', 'Globe', 'c'])
    expect(page().querySelector('.s3d-failure')!.textContent).toContain('Lost, Away')
    press('Escape')
    await flushPromises()
    // It leaves as a model. What could not be reached is on its card alone, and
    // that card stays.
    const [last] = kept().slice(-1)
    expect(last).toMatchObject({ names: ['Globe', 'Globe', 'c'], replaces: {} })
  })

  /** A plate of the favourites over an element of the window. */
  async function plate(type: string, on: Element, run = 'run_1', media_type = 'image') {
    const e = Object.assign(new Event(type, { bubbles: true, cancelable: true }), {
      dataTransfer: { types: [FAVORITE_DT], getData: (wanted: string) => (wanted === FAVORITE_DT ? JSON.stringify({ run_id: run, media_type }) : '') },
    })
    on.dispatchEvent(e)
    await flushPromises()
    return e
  }
  const RUN = {
    input_text: 'a fox of light', schema: 'some_config', timestamp: '2026-12-17T10:00:00',
    media_outputs: [{ type: 'image', url: '/api/media/image/run_1/0' }, { type: '3d', url: '/api/media/3d/run_1' }],
  }

  it('opens a picture of the table on a sheet, called by its kind where it has no words', async () => {
    wrapper.unmount()
    stand.cardsAsked = []
    stand.words = []
    await open([], [{ src: '/api/media/uploads/1', prompt: '', madeBy: '', flat: 'image' } as never])
    expect(stand.cardsAsked).toMatchObject([{ url: '/api/media/uploads/1', flat: 'image', title: 'Picture' }])
    expect(stand.words).toEqual(['Picture'])
  })

  it('says that the prompt names no object where it came with none', async () => {
    wrapper.unmount()
    await open([], [CARD], [], { wanted: { objects: [], text: 'very quiet' } })
    expect(page().querySelector('.s3d-failure')!.textContent).toBe('The prompt names no object.')
  })

  describe('Blender', () => {
    const cards = () => [...page().querySelectorAll<HTMLButtonElement>('.s3d-card')]
    beforeEach(() => { Object.assign(URL, { createObjectURL: () => 'blob:view', revokeObjectURL() {} }) })

    it('renders the scene as it is seen, and shows the picture large', async () => {
      let done!: (src: string) => void
      stand.render = vi.fn(() => new Promise((go) => { done = go }))
      button('Render with Blender').click()
      await flushPromises()
      expect(stand.render.mock.calls[0][0]).toMatchObject({ names: stand.words, view: 'the view' })
      expect(cards()[0]!.disabled).toBe(true)
      expect(button('Stop').disabled).toBe(false)
      done('/rendered.jpg')
      await flushPromises()
      expect(button('Render with Blender').disabled).toBe(false)
      expect(cards()[0]!.querySelector('img')!.getAttribute('src')).toBe('/rendered.jpg')
      cards()[0]!.click()
      await flushPromises()
      expect(page().querySelector('.mfs img')!.getAttribute('src')).toBe('/rendered.jpg')
    })

    it('says why no picture came, and leaves no card', async () => {
      stand.render = async () => { throw Object.assign(new Error('502'), { response: { data: { error: 'Blender: no memory' } } }) }
      button('Render with Blender').click()
      await flushPromises()
      expect(page().querySelector('.s3d-failure')!.textContent).toBe('The scene was not rendered: Blender: no memory')
      expect(cards()).toEqual([])
      expect(button('Render with Blender').disabled).toBe(false)
    })

    it('stops Blender by the button that started it, and leaves no card and no failure', async () => {
      let sent!: AbortSignal
      stand.render = (_: any, signal: AbortSignal) => { sent = signal; return until(signal) }
      button('Render with Blender').click()
      await flushPromises()
      expect(cards()).toHaveLength(1)
      button('Stop').click()
      await flushPromises()
      expect(sent.aborted).toBe(true)
      expect(cards()).toEqual([])
      expect(page().querySelector('.s3d-failure')).toBeNull()
      expect(button('Render with Blender').disabled).toBe(false)
    })

    it('saves the scene as a Blender file', async () => {
      const file = new Blob(['BLENDER'])
      blend.mockResolvedValue(file)
      button('Save as Blender file').click()
      await flushPromises()
      expect(blend.mock.calls[0]![0]).toMatchObject({ names: stand.words, view: 'the view' })
      expect(saved).toHaveBeenCalledWith(file, 'scene_ai_generated.blend')
    })

    it('is not offered where the server has none', async () => {
      wrapper.unmount()
      vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, status: 200, json: async () => ({ blender: false, things: [] }) })))
      await open()
      expect(button('Render with Blender')).toBeNull()
    })
  })

  it('says at every button of the bars what it is called, and keeps things solid until that is switched off', async () => {
    const tools = [...page().querySelectorAll<HTMLElement>('.s3d-tools .s3t')]
    const solid = tools.find((one) => one.querySelector('[aria-label="Solid objects"]'))!
    vi.useFakeTimers()
    for (const one of tools) {
      one.dispatchEvent(new PointerEvent('pointerenter', { pointerType: 'mouse' }))
      vi.advanceTimersByTime(400)
      await nextTick()
      expect(page().querySelector('.info-card b')?.textContent).toBe(one.querySelector('button')!.getAttribute('aria-label'))
    }
    solid.dispatchEvent(new PointerEvent('pointerenter', { pointerType: 'mouse' }))
    vi.advanceTimersByTime(400)
    await nextTick()
    expect(page().querySelector('.info-card')!.textContent).toContain('Objects stop at one another')
    vi.useRealTimers()
    solid.querySelector('button')!.click()
    expect(stand.solid).toBe(false)
    await nextTick()
    expect(page().querySelector('.info-card')).toBeNull()
    document.body.dispatchEvent(new KeyboardEvent('keydown', { key: 'c', bubbles: true }))
    expect(stand.solid).toBe(true)
    document.body.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowLeft', bubbles: true }))
    expect(stand.slid).toEqual([-0.08, 0])
  })

  it('names title, address and change where the licence asks for them', async () => {
    post.mockResolvedValue({ change: { do: 'add', what: 'cow_brown' }, reply: '' })
    await say('A cow.')
    expect(stand.asked.origin).toBe('S · Kuh · B · CC BY 4.0 · s/kuh · changed for the browser')
  })

  it('holds the bar of the favourites as long as it is open, and takes what can stand in a scene', () => {
    const { galleryHost } = useFavoritesStore()
    expect(page().querySelector('.s3d')!.contains(galleryHost!.el)).toBe(true)
    expect((['3d', 'image', 'video', 'composition', 'audio', 'p5', 'canvas'] as const).filter(galleryHost!.takes))
      .toEqual(['3d', 'image', 'video', 'composition'])
    wrapper.unmount()
    expect(useFavoritesStore().galleryHost).toBeNull()
  })

  it('stands a favourite where it was let go, with what it came from', async () => {
    get.mockResolvedValue({ data: RUN })
    const canvas = page().querySelector('canvas')!
    expect((await plate('dragover', canvas)).defaultPrevented).toBe(true)
    expect(stand.marked).toEqual({ x: 1, y: 0, z: 2 })
    await plate('drop', canvas)
    expect(stand.asked).toMatchObject({ url: '/api/media/image/run_1/0', flat: 'image', measureless: true, title: 'a fox of light' })
    expect(stand.asked.origin).toMatch(/^<some_config> · .*2026|26.* · a fox of light$/)
    stand.opened!()
    await flushPromises()
    expect(stand.at).toEqual({ x: 1, y: 0, z: 2 })
    expect(stand.marked).toBeNull()
    expect(page().querySelector('.s3d-change')!.textContent).toContain('from the favorites')
    await plate('drop', canvas, 'run_1', '3d')
    expect(stand.asked).toMatchObject({ url: '/api/media/3d/run_1' })
    expect(stand.asked.flat).toBeUndefined()
  })

  it('brings in what was kept out of a scene as the things it holds', async () => {
    get.mockResolvedValue({ data: {
      schema: 'scene3d', timestamp: '2026-12-18T10:00:00', input_text: 'Chair, Lamp',
      media_outputs: [{ type: 'image', url: '/kept.jpg' }, { type: '3d', url: '/kept.glb' }],
    } })
    expect(await ownThing('run_9', '3d', (id) => id)).toMatchObject({ src: '/kept.glb', kept: true })
    stand.scenes = { '/kept.glb': { from: [], things: ['Chair', 'Lamp'] } }
    wrapper.unmount()
    await open([], [CARD], [{ id: 'run_9', kind: '3d', src: '/kept.glb', thumb: '', prompt: 'Chair, Lamp', madeBy: 'M', madeAt: '', kept: true }])
    post.mockResolvedValue({ change: { do: 'add', what: 'own1', on: '1' }, reply: '' })
    await say('The two from before.')
    expect(post.mock.calls.at(-1)![1].library).toEqual([{ id: 'own1', kind: '3d', name: 'Chair, Lamp', kept: true }])
    stand.opened!()
    await flushPromises()
    expect(stand.words.slice(-3)).toEqual(['Chair', 'Lamp', 'put_on'])
    expect(stand.acts.at(-1)).toMatchObject({ do: 'put_on', id: ['1', '1'], on: '1' })
    expect([...page().querySelectorAll('.s3d-change b')].at(-1)!.textContent).toBe('Chair, Lamp')
  })

  it('keeps a favourite in the library, where a press and the dialogue bring it in', async () => {
    get.mockResolvedValue({ data: RUN })
    expect((await plate('dragover', page().querySelector('.s3d-side')!)).defaultPrevented).toBe(false)
    await plate('dragover', button('Library'))
    for (let twice = 0; twice < 2; twice++) await plate('drop', page().querySelector('.s3b')!, 'run_1', '3d')
    const shelved = wrapper.emitted('shelve')!.at(-1)![0] as any[]
    expect(shelved).toMatchObject([{
      id: 'run_1', kind: '3d', src: '/api/media/3d/run_1', thumb: '/api/media/image/run_1/0/thumb', madeBy: '<some_config>',
    }])
    page().querySelector<HTMLElement>('.s3b-take')!.click()
    expect(stand.asked).toMatchObject({ url: '/api/media/3d/run_1', title: 'a fox of light' })

    post.mockResolvedValue({ change: { do: 'add', what: 'own1' }, reply: '' })
    await say('Another fox.')
    expect(post.mock.calls[0]![1].library).toEqual([{ id: 'own1', kind: '3d', name: 'a fox of light' }])
    stand.opened!()
    await flushPromises()
    expect([...page().querySelectorAll('.s3d-change b')].at(-1)!.textContent).toMatch(/^a fox of light( 2)?$/)

    button('Remove from the library').click()
    expect(wrapper.emitted('shelve')!.at(-1)![0]).toEqual([])
  })

  it('takes an object of a kept list the library no longer holds as one to be built', async () => {
    wrapper.unmount()
    const entry = { what: '', size: [1, 1, 1], count: 1, text: '', made: [] }
    await open([], [], [], { list: [
      { ...entry, id: 1, name: 'Cow', found: 'gone_cow', source: 'gone_cow' },
      { ...entry, id: 2, name: 'Ladder', found: 'wooden_ladder', source: 'wooden_ladder' },
    ] })
    const chosen = [...page().querySelectorAll<HTMLSelectElement>('select[aria-label="Source"]')].map(({ value }) => value)
    expect(chosen).toEqual(['*built', 'wooden_ladder'])
  })

  it('opens the folders of the library and stands an object where it was let go', async () => {
    button('Library').click()
    await flushPromises()
    expect(page().querySelector('.s3b-take')).toBeNull()
    for (const folder of ['Tools', 'Garden tools and ladders']) {
      [...page().querySelectorAll<HTMLElement>('.s3b-folder')].find((row) => row.textContent!.includes(folder))!.click()
      await flushPromises()
    }
    const ladder = page().querySelector('.s3b-take')!
    expect(ladder.textContent).toContain('Stepladder')
    const carried: Record<string, string> = {}
    const dataTransfer = {
      get types() { return Object.keys(carried) },
      setData: (type: string, value: string) => { carried[type] = value },
      getData: (type: string) => carried[type] ?? '',
    }
    for (const [type, on] of [['dragstart', ladder], ['dragover', page().querySelector('canvas')!], ['drop', page().querySelector('canvas')!]] as const) {
      on.dispatchEvent(Object.assign(new Event(type, { bubbles: true, cancelable: true }), { dataTransfer }))
      await flushPromises()
    }
    expect(stand.asked).toMatchObject({
      title: 'Stepladder', origin: 'S · A · CC0', long: 2,
      parts: [{ node: 'steps_1', title: 'Steps' }, { node: 'leg_1', title: 'Frame 1' }, { node: 'leg_2', title: 'Frame 2' }],
    })
    stand.opened!()
    await flushPromises()
    expect(stand.at).toEqual({ x: 1, y: 0, z: 2 })
  })

  it('says why a favourite did not come', async () => {
    get.mockRejectedValue(Object.assign(new Error('HTTP 404'), { isAxiosError: true, response: { status: 404, data: { error: 'Run not found' } } }))
    await plate('drop', page().querySelector('canvas')!)
    expect(page().querySelector('.s3d-failure')!.textContent).toContain('“Picture” could not be opened: Run not found')
    expect(stand.marked).toBeNull()
  })

  it('stops and starts the videos', async () => {
    stand.events.changed()
    await flushPromises()
    button('Pause the videos').click()
    expect(stand.rolling).toBe(false)
    press('p')
    expect(stand.rolling).toBe(true)
  })

  it('keeps a file that is let go over it from opening in place of the page', () => {
    const drop = Object.assign(new Event('drop', { bubbles: true, cancelable: true }), { dataTransfer: { types: ['Files'], getData: () => '', files: [] } })
    field().dispatchEvent(drop)
    expect(drop.defaultPrevented).toBe(true)
  })
})
