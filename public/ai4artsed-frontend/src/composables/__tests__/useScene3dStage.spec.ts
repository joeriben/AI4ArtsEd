/* eslint-disable @typescript-eslint/no-explicit-any -- the mocks stand in for untyped parts */
import { afterEach, beforeEach, describe, it, expect, vi } from 'vitest'

/* The stage with the real three.js and a renderer that draws nothing: what is
   tested is where things stand. The file a thing is loaded from is a group of
   boxes named in its address: "name:w,h,d@x,y,z" joined by "+". A picture is
   two hundred wide and a hundred high. */
vi.mock('three', async (original) => {
  const three = await original<any>()
  class Renderer {
    shadowMap = {}
    setPixelRatio() {}
    setSize() {}
    setAnimationLoop() {}
    render() {}
    dispose() {}
    forceContextLoss() {}
    capabilities = { getMaxAnisotropy: () => 8 }
  }
  class Surroundings {
    fromScene() { return { texture: null, dispose() {} } }
    dispose() {}
  }
  class TextureLoader {
    async loadAsync() { return Object.assign(new three.Texture(), { image: { width: 200, height: 100 } }) }
  }
  return { ...three, WebGLRenderer: Renderer, PMREMGenerator: Surroundings, TextureLoader }
})
/* A file the stage wrote (`model`) is read as the browser reads it. */
const written = vi.hoisted(() => new Map<string, ArrayBuffer>())
vi.mock('three/examples/jsm/loaders/GLTFLoader.js', async () => {
  const { Group, Mesh, BoxGeometry, MeshBasicMaterial } = await import('three')
  const { GLTFLoader: Reader } = await vi.importActual<any>('three/examples/jsm/loaders/GLTFLoader.js')
  class GLTFLoader {
    async loadAsync(url: string) {
      const file = written.get(url)
      if (file) return new Reader().parseAsync(file, '')
      const scene = new Group()
      for (const one of url.split('+')) {
        const [name, rest] = one.split(':') as [string, string]
        const [size, at] = rest.split('@').map((s) => s.split(',').map(Number)) as [number[], number[]]
        const mesh = new Mesh(new BoxGeometry(...size), new MeshBasicMaterial())
        // "arm/torso": the arm hangs in the torso.
        const [own, above] = name.split('/') as [string, string?]
        mesh.name = own
        mesh.position.set(...(at as [number, number, number]))
        ;(above ? scene.getObjectByName(above)! : scene).add(mesh)
      }
      return { scene }
    }
  }
  return { GLTFLoader }
})

import { createScene3dStage, PieceGone, type Act, type Piece, type Scene3dStage } from '../useScene3dStage'

describe('the camera travelling', () => {
  it('keeps its views in what can be taken back, and hands Blender the way picture by picture', () => {
    const before = stage.capture()
    const first = stage.stopHere()
    const [x, y, z] = first.at as [number, number, number]
    stage.setTravel({ stops: [first, { ...first, at: [x + 2, y, z], lens: 80 }], seconds: 2 })
    const seen = stage.seen(true)
    expect(seen.path!.rate).toBe(30)
    expect(seen.path!.frames).toHaveLength(61)
    expect(seen.path!.frames.map((f) => f.lens).filter((_, i, all) => i === 0 || i === all.length - 1)).toEqual([first.lens, 80])
    expect(seen.path!.frames[0]!.matrix).toEqual(seen.eye.matrix.map((n) => expect.closeTo(n, 2)))
    expect(stage.seen().path).toBeUndefined()
    stage.restore(before)
    expect(stage.travel().stops).toEqual([])
    expect(stage.seen(true).path).toBeNull()
    stage.setTravel({ stops: [], seconds: 600 })
    expect(stage.travel().seconds).toBe(60)
  })

  it('makes no video without a way', async () => {
    await expect(stage.film(new AbortController().signal, () => {})).rejects.toThrow('no way')
  })
})

/** A plate of a metre, ten centimetres thick, reaching below what it is built to. */
const FOOT = { name: 'Foot', look: { color: '#333333' }, solids: [{ solid: 'box' as const, size: [1, 0.1, 1] as [number, number, number], at: [0, -0.05, 0] as [number, number, number] }] }
const CABINET = 'body:1,2,0.5@0,1,0+drawer:0.4,0.2,0.5@0,1,0.01'
const CAN = 'can:0.2,0.2,0.4@5,0,5'
let stage: Scene3dStage
let canvas: HTMLCanvasElement
let cabinet: Piece, can: Piece, chair: Piece
let selected: Piece[] = []

/** The box of a piece, as the dialogue is told it. */
function box(id: string) {
  const things = stage.describe().things as any[]
  return things.flatMap((t) => [t, ...(t.parts ?? [])]).find((p) => p.id === id)
}
const middle = (id: string) => {
  const { from, to } = box(id)
  return from.map((f: number, i: number) => (f + to[i]) / 2)
}

beforeEach(async () => {
  vi.stubGlobal('ResizeObserver', class { observe() {} disconnect() {} })
  const host = document.createElement('div')
  host.getBoundingClientRect = () => ({ width: 800, height: 600 }) as DOMRect
  canvas = document.createElement('canvas')
  stage = createScene3dStage(host, canvas, document.createElement('div'), {
    selected: (pieces) => { selected = pieces }, handling: () => {}, handled: () => {}, changed: () => {},
  })
  cabinet = await stage.add({
    url: CABINET, title: 'Cabinet', origin: '',
    parts: [{ node: 'body', title: 'Body' }, { node: 'drawer', title: 'Drawer' }, { node: 'gone', title: 'Gone' }],
  })
  can = await stage.add({ url: CAN, title: 'Can', origin: '' })
  chair = await stage.add({ url: 'chair:2,4,2@0,0,0', title: 'Chair', origin: '', measureless: true })
  stage.lineUp()
})
afterEach(() => {
  stage.dispose()
  vi.unstubAllGlobals()
})

describe('the scene of the 3D window', () => {
  it('has clouds where somebody asks for them, and hands them to Blender', () => {
    expect([stage.light().cloud, stage.seen().clouds]).toEqual([0, null])
    stage.carryOut({ do: 'light', direction: 38, height: 46, cloud: 50 })
    const { share, overhead, spot } = stage.seen().clouds!
    expect(share).toBe(0.5)
    for (const one of [...overhead, ...spot]) expect(one).toBeGreaterThan(0)
    // Moving the sun alone leaves them, and a light kept before there were any has none.
    stage.carryOut({ do: 'light', direction: 0, height: 20 })
    expect(stage.light()).toEqual({ direction: 0, height: 20, cloud: 50 })
    stage.setLight({ direction: 0, height: 20 })
    expect([stage.light().cloud, stage.seen().clouds]).toEqual([0, null])
  })

  it('looks for shadows under clouds from right above what stands there', () => {
    const lights = () => {
      let scene = cabinet.object
      while (scene.parent) scene = scene.parent
      return scene.children.filter((o: any) => o.isDirectionalLight).map(({ shadow, position }: any) => ({ ...shadow, away: position.length() }))
    }
    expect(lights().map(({ camera, radius }: any) => [camera.near, radius])).toEqual([[0.5, 0], [0.5, 0]])
    stage.setLight({ direction: 0, height: 46, cloud: 50 })
    const [sun, cover] = lights()
    // The cabinet is the highest thing, at two metres.
    expect(cover.away - cover.camera.near).toBeCloseTo(2.05)
    expect(sun.camera.near).toBeGreaterThan(0.5)
    for (const one of [sun, cover]) expect(one.radius).toBeLessThan(0)
    stage.setLight({ direction: 0, height: 46 })
    expect(lights().map(({ camera, radius }: any) => [camera.near, radius])).toEqual([[0.5, 0], [0.5, 0]])
  })

  it('stands every thing on the floor, a made one at one metre', () => {
    for (const id of ['1', '2', '3']) expect(box(id).from[1]).toBeCloseTo(0)
    expect(box('3').to[1]).toBeCloseTo(1)
    expect(box('3').to[0] - box('3').from[0]).toBeCloseTo(0.5)
    expect(cabinet.parts.map((p) => p.id)).toEqual(['1.1', '1.2'])
  })

  const acts: [string, Act][] = [
    ['place at a point', { do: 'place', id: '2', x: 3, z: 1 }],
    ['place beside', { do: 'place', id: '2', beside: '1', side: 'behind' }],
    ['put on', { do: 'put_on', id: '2', on: '1' }],
    ['move', { do: 'move', id: '2', by: [0.1, 0.2, 0.3] }],
    ['turn', { do: 'turn', id: '2', degrees: 30 }],
    ['tip over', { do: 'turn', id: '2', degrees: 90, axis: [0, 0, 1] }],
    ['size', { do: 'size', id: '2', factor: [2, 1, 1] }],
    ['remove', { do: 'remove', id: '2' }],
    ['a part moves', { do: 'move', id: '1.2', by: [0, 0, 0.3] }],
    ['a part is sized', { do: 'size', id: '1.2', factor: [0.5, 0.5, 0.5] }],
    ['a part comes to it', { do: 'alter', id: '3', parts: [FOOT] }],
    ['a part takes the place of another', { do: 'alter', id: '1', parts: [{ ...FOOT, instead_of: '1.2' }] }],
    ['a part goes, and the name changes', { do: 'alter', id: '1', without: ['1.2'], name: 'Box' }],
    ['the light', { do: 'light', direction: -40, height: 10 }],
  ]
  it.each(acts)('%s: touches what is named and nothing else, and goes back', (_name, act) => {
    const before = stage.describe()
    const was = stage.capture()
    stage.carryOut(act)
    const after = stage.describe()
    expect(after).not.toEqual(before)
    const named = 'id' in act ? String(act.id) : ''
    const others = (s: typeof before) => (s.things as any[]).filter((t) => t.id !== named.split('.')[0])
    expect(others(after)).toEqual(others(before))
    if (named.includes('.')) expect(box('1.1')).toEqual((before.things as any[])[0].parts[0])
    stage.restore(was)
    expect(stage.describe()).toEqual(before)
  })

  it('puts a thing on the surface under the middle of it', () => {
    stage.carryOut({ do: 'put_on', id: '2', on: '1' })
    expect(box('2').from[1]).toBeCloseTo(2)
    expect(middle('2')[0]).toBeCloseTo(middle('1')[0])
  })

  it('moves by what was asked, whatever the thing was turned and sized to before', () => {
    stage.carryOut({ do: 'turn', id: '1', degrees: 90 })
    stage.carryOut({ do: 'size', id: '1', factor: [2, 2, 2] })
    const before = middle('1.2')
    stage.carryOut({ do: 'move', id: '1.2', by: [0, 0, 0.3] })
    const after = middle('1.2')
    expect(after[0]).toBeCloseTo(before[0])
    expect(after[2] - before[2]).toBeCloseTo(0.3)
  })

  it('keeps a thing on the floor when it is tipped over or sized', () => {
    stage.carryOut({ do: 'turn', id: '1', degrees: 90, axis: [0, 0, 1] })
    expect(box('1').from[1]).toBeCloseTo(0)
    expect(box('1').to[1]).toBeCloseTo(1)
    stage.carryOut({ do: 'size', id: '3', factor: [2, 2, 2] })
    expect(box('3').from[1]).toBeCloseTo(0)
    expect(box('3').to[1]).toBeCloseTo(2)
  })

  it('measures what a change did', () => {
    const before = stage.capture()
    stage.carryOut({ do: 'turn', id: '2', degrees: -30 })
    expect(stage.measure(can, before).turned).toBeCloseTo(-30, 3)
    expect(stage.measure(can, before).moved).toBeCloseTo(0)
    stage.carryOut({ do: 'move', id: '2', by: [0, 0.3, 0.4] })
    expect(stage.measure(can, before).moved).toBeCloseTo(0.5)
    stage.carryOut({ do: 'size', id: '3', factor: [1, 2, 1] })
    stage.measure(chair, before).grown.forEach((g, i) => expect(g).toBeCloseTo([1, 2, 1][i]!))
  })

  it('turns a part as it is, in a thing that was made wider', () => {
    stage.carryOut({ do: 'size', id: '1', factor: [2, 1, 1] })
    const before = stage.capture()
    const drawer = cabinet.parts[1]!
    stage.carryOut({ do: 'turn', id: '1.2', degrees: 45 })
    const { turned, grown } = stage.measure(drawer, before)
    expect(turned).toBeCloseTo(45, 3)
    grown.forEach((g) => expect(g).toBeCloseTo(1, 4))
    stage.carryOut({ do: 'turn', id: '1.2', degrees: 45 })
    expect(box('1.2').to[2] - box('1.2').from[2]).toBeCloseTo(0.8)
    expect(box('1.2').to[0] - box('1.2').from[0]).toBeCloseTo(0.5)
  })

  it('spreads several around a thing, their fronts to it, clear of what stands there', async () => {
    const some: Piece[] = []
    for (let i = 0; i < 4; i++) some.push(await stage.add({ url: 'seat:0.4,0.9,0.5@0,0,0', title: `Seat ${i}`, origin: '' }))
    stage.surround(some.map((piece) => [piece]), cabinet)
    const table = middle('1')
    const apart = (a: any, b: any) => a.to[0] <= b.from[0] + 1e-6 || a.from[0] >= b.to[0] - 1e-6 || a.to[2] <= b.from[2] + 1e-6 || a.from[2] >= b.to[2] - 1e-6
    for (const piece of some) {
      const at = middle(piece.id)
      const way = [table[0]! - at[0]!, table[2]! - at[2]!]
      const { front } = box(piece.id)
      expect((way[0]! * front[0] + way[1]! * front[1]) / Math.hypot(way[0]!, way[1]!)).toBeGreaterThan(0.99)
      for (const other of ['1', '2', ...some.filter((one) => one !== piece).map(({ id }) => id)]) expect(apart(box(piece.id), box(other))).toBe(true)
    }
  })

  it('stands a second thing on a thing next to the first', async () => {
    stage.carryOut({ do: 'put_on', id: '2', on: '1' })
    const enter = await stage.open({ url: CAN, title: 'Can 2', origin: '' })
    expect(stage.describe().things).toHaveLength(3)
    const second = enter()[0]!
    stage.carryOut({ do: 'put_on', id: second.id, on: '1' })
    const [a, b] = [box('2'), box(second.id)]
    expect(b.from[1]).toBeCloseTo(2)
    expect(a.to[0] <= b.from[0] + 1e-9 || a.from[0] >= b.to[0] - 1e-9).toBe(true)
    expect(b.from[0]).toBeGreaterThanOrEqual(box('1').from[0])
    expect(b.to[0]).toBeLessThanOrEqual(box('1').to[0])
  })

  it('puts a second thing beside a thing further out than the first', async () => {
    const second = await stage.add({ url: CAN, title: 'Can 2', origin: '' })
    stage.carryOut({ do: 'place', id: '2', beside: '1', side: 'left' })
    stage.carryOut({ do: 'place', id: second.id, beside: '1', side: 'left' })
    const [a, b] = [box('2'), box(second.id)]
    const apart = a.to[0] <= b.from[0] || a.from[0] >= b.to[0] || a.to[2] <= b.from[2] || a.from[2] >= b.to[2]
    expect(apart).toBe(true)
  })

  it('names the last part of a thing, and ends the thing with it', () => {
    stage.carryOut({ do: 'remove', id: '1.2' })
    // What consists of one part alone is one thing, with nothing to open.
    expect(box('1').parts).toBeUndefined()
    const before = stage.capture()
    stage.carryOut({ do: 'remove', id: '1' })
    expect(box('1')).toBeUndefined()
    stage.restore(before)
    expect(box('1')).toBeDefined()
    expect(() => stage.find('1.2')).toThrow(PieceGone)
  })

  it('knows a piece that is no longer there no more', async () => {
    const before = stage.capture()
    const ladder = await stage.add({ url: 'ladder:1,1,1@0,0,0', title: 'Ladder', origin: '' })
    expect(stage.describe().things).toHaveLength(4)
    stage.restore(before)
    expect(stage.describe().things).toHaveLength(3)
    expect(() => stage.carryOut({ do: 'move', id: ladder.id, by: [1, 0, 0] })).toThrow(PieceGone)
  })

  it('builds onto a thing, sets it down again and names what it consists of then', () => {
    const before = stage.capture()
    stage.carryOut({ do: 'alter', id: '3', parts: [FOOT], name: 'Chair on a plate' }, 'a model')
    const thing = box('3')
    expect(thing.name).toBe('Chair on a plate')
    expect(thing.from[1]).toBeCloseTo(0)
    expect(thing.to[1]).toBeCloseTo(1.1)
    expect(thing.parts.map((p: any) => p.name)).toEqual(['Chair', 'Foot'])
    expect(thing.parts[1].built).toEqual({ look: FOOT.look, solids: FOOT.solids })
    expect(thing.parts[1].own.from[1]).toBeCloseTo(-0.1)
    expect(chair.parts[1]!.origin).toBe('a model')
    stage.restore(before)
    expect(box('3').name).toBe('Chair')
    expect(box('3').parts).toBeUndefined()
  })

  it('lays a part that takes the place of a built one as that one lay', () => {
    const table = stage.build({ title: 'Table', origin: '', parts: [FOOT, { ...FOOT, name: 'Lid' }] })()
    stage.carryOut({ do: 'move', id: `${table.id}.2`, by: [0, 0.5, 0] })
    stage.carryOut({ do: 'alter', id: table.id, parts: [{ ...FOOT, name: 'Round lid', instead_of: `${table.id}.2` }] })
    const parts = box(table.id).parts
    expect(parts.map((p: any) => p.name)).toEqual(['Foot', 'Round lid'])
    expect(parts[1].to[1] - parts[0].to[1]).toBeCloseTo(0.5)
  })

  it('finds room inside of walls and on a carpet, and none in them', () => {
    const wall = (name: string, x: number) => ({ ...FOOT, name, solids: [{ solid: 'box' as const, size: [0.1, 2.5, 8] as [number, number, number], at: [x, 1.25, 0] as [number, number, number] }] })
    const floor = { ...FOOT, name: 'Carpet', solids: [{ solid: 'box' as const, size: [8, 0.02, 8] as [number, number, number], at: [0, 0.01, 0] as [number, number, number] }] }
    const room = stage.build({ title: 'Room', origin: '', parts: [wall('Left', -4), wall('Right', 4), floor] })()
    stage.carryOut({ do: 'place', id: room.id, x: 0, z: 0 })
    const stool = stage.build({ title: 'Stool', origin: '', parts: [{ ...FOOT, solids: [{ solid: 'cylinder', radius: 0.2, height: 0.4, at: [0, 0.2, 0] }] }] })()
    expect(Math.abs(middle(stool.id)[0])).toBeLessThan(3.8)
    expect(box(stool.id).from[1]).toBeCloseTo(0.02)
  })

  it('lets nothing into anything else while things are solid, and everything once they are not', () => {
    const apart = (a: any, b: any) => [0, 1, 2].some((i) => a.to[i] <= b.from[i] + 0.003 || a.from[i] >= b.to[i] - 0.003)
    const there = middle('1')
    const into = (): void => { stage.carryOut({ do: 'place', id: '2', x: there[0]!, z: there[2]! }) }
    const was = stage.capture()
    into()
    expect(apart(box('1'), box('2'))).toBe(true)
    expect(box('2').from[1]).toBeCloseTo(0)
    for (const act of [
      () => stage.carryOut({ do: 'move', id: '2', by: [-3, 0, 0] }),
      () => stage.setPose(can, { at: [there[0]!, 0.3, there[2]!] }),
      () => stage.carryOut({ do: 'size', id: '2', factor: [8, 8, 8] }),
      () => stage.carryOut({ do: 'move', id: '1.2', by: [2, 0, 0] }),
    ]) {
      stage.restore(was)
      act()
      for (const part of ['1.1', '1.2']) for (const other of ['2', '3']) expect(apart(box(part), box(other))).toBe(true)
    }
    stage.restore(was)
    stage.carryOut({ do: 'move', id: '2', by: [0, -1, 0] })
    expect(box('2').from[1]).toBeCloseTo(0)
    stage.setSolid(false)
    into()
    expect(apart(box('1'), box('2'))).toBe(false)
    stage.setSolid(true)
    expect(apart(box('1'), box('2'))).toBe(false)
  })

  it('turns several together about the middle of them', () => {
    const [left, right] = [box('2').from[0], box('3').to[0]]
    stage.carryOut({ do: 'turn', id: ['2', '3'], degrees: 180 })
    expect(box('3').from[0]).toBeCloseTo(left)
    expect(box('2').to[0]).toBeCloseTo(right)
    expect(box('2').from[1]).toBeCloseTo(0)
  })

  it('selects a thing or its part, never both', () => {
    stage.select([cabinet])
    stage.toggle(can)
    expect(selected).toEqual([cabinet, can])
    stage.toggle(cabinet.parts[1]!)
    expect(selected).toEqual([can, cabinet.parts[1]])
    stage.carryOut({ do: 'remove', id: '2' })
    expect(selected).toEqual([cabinet.parts[1]])
  })

  it('copies a thing with its parts, and each goes its own way after that', () => {
    const copy = stage.duplicate(cabinet, 'Cabinet 2')
    expect(copy.parts.map((p) => p.title)).toEqual(['Body', 'Drawer'])
    const before = box('1')
    stage.carryOut({ do: 'move', id: copy.parts[1]!.id, by: [0, 1.5, 0] })
    expect(box('1')).toEqual(before)
    expect(box(copy.id).to[1]).toBeGreaterThan(before.to[1])
  })

  it('reads a piece in numbers, and puts it where they say', () => {
    stage.setPose(can, { at: [1, 0.5, 2] })
    stage.setPose(can, { turn: [0, 90, 0] })
    stage.setPose(can, { size: [0.4, 0.4, 0.8] })
    const { at, turn, size } = stage.pose(can)
    ;[1, 0.5, 2].forEach((n, i) => expect(at[i]).toBeCloseTo(n))
    expect(turn[1]).toBeCloseTo(90)
    ;[0.4, 0.4, 0.8].forEach((n, i) => expect(size[i]).toBeCloseTo(n))
    stage.toFloor([can])
    expect(box('2').from[1]).toBeCloseTo(0)
  })

  it('brings a kept scene back as it lay: files, built parts, copies, names, what is hidden and what is gone', async () => {
    stage.carryOut({ do: 'size', id: '1', factor: [2, 1, 1] })
    stage.carryOut({ do: 'turn', id: '1.2', degrees: 45 })
    stage.duplicate(cabinet.parts[1]!, 'Drawer 2')
    stage.duplicate(cabinet, 'Cabinet 2')
    stage.carryOut({ do: 'remove', id: '1.1' })
    stage.carryOut({ do: 'alter', id: '3', parts: [FOOT, { ...FOOT, name: 'Seat', instead_of: '3.1' }], name: 'Chair on a plate' }, 'a model')
    stage.carryOut({ do: 'remove', id: '2' })
    stage.setHidden(stage.find('1.2'), true)
    stage.carryOut({ do: 'light', direction: -40, height: 10, cloud: 60 })
    const numbers = (s: any) => JSON.parse(JSON.stringify(s, (key, v) => key === 'id' ? undefined : typeof v === 'number' ? Math.round(v * 100) / 100 + 0 : v))
    const was = numbers(stage.describe())
    const hidden = stage.list().map((t) => [t.title, t.hidden, t.parts.map((p) => p.hidden)])

    const kept = JSON.parse(JSON.stringify(stage.keep()))
    for (const thing of stage.list()) stage.carryOut({ do: 'remove', id: thing.id })
    stage.setLight({ direction: 0, height: 0 })
    for (const thing of kept.things) (await stage.bring(thing))()
    stage.setLight(kept.light)
    stage.goBack(kept.view)

    expect(numbers(stage.describe())).toEqual(was)
    expect(stage.list().map((t) => [t.title, t.hidden, t.parts.map((p) => p.hidden)])).toEqual(hidden)
    expect(stage.keep()).toEqual(kept)
  })

  it('brings a model to the length and the front the library says', async () => {
    const car = await stage.add({ url: 'car:1,1,2@0,0,0+lamp:1,1,0.5@0,0,-1.25', title: 'Car', origin: '', long: 5, turn: 180, parts: [{ node: 'car', title: 'Body' }, { node: 'lamp', title: 'Lamp' }] })
    const { from, to } = box(car.id)
    expect(to[2] - from[2]).toBeCloseTo(5)
    // The lamp was at the back of the file and is at the front now.
    expect(middle(`${car.id}.2`)[2]).toBeGreaterThan(middle(`${car.id}.1`)[2])
  })

  it('takes a part out of another one it hangs in', async () => {
    const parts = [{ node: 'torso', title: 'Torso' }, { node: 'arm', title: 'Arm' }]
    const figure = await stage.add({ url: 'torso:1,2,1@0,1,0+arm/torso:0.2,1,0.2@0.6,0,0', title: 'Figure', origin: '', parts })
    const arm = box(`${figure.id}.2`)
    stage.carryOut({ do: 'move', id: `${figure.id}.1`, by: [0, 0, 1] })
    expect(box(`${figure.id}.2`)).toEqual(arm)
    stage.carryOut({ do: 'remove', id: `${figure.id}.1` })
    expect(box(figure.id)).toMatchObject({ from: arm.from, to: arm.to })
  })

  it('stands what towers over everything behind it, and steps back to see it', async () => {
    const { toward } = stage.viewer()
    const tower = await stage.add({ url: 'tower:4,14,4@0,7,0', title: 'Tower', origin: '' })
    for (const id of ['1', '2', '3']) {
      const [x, , z] = middle(id), [tx, , tz] = middle(tower.id)
      expect((x - tx) * toward[0] + (z - tz) * toward[1]).toBeGreaterThan(2)
    }
    const far = () => { const { at, target } = stage.keep().view; return Math.hypot(...at.map((v, i) => v - target[i]!)) }
    const was = far()
    stage.show([tower])
    expect(far()).toBeGreaterThan(Math.max(was, 20))
  })

  const write = async (url: string, mesh: Blob) => written.set(url, await new Promise<ArrayBuffer>((done) => {
    const reader = new FileReader()
    reader.onload = () => done(reader.result as ArrayBuffer)
    reader.readAsArrayBuffer(mesh)
  }))
  const extent = (id: string) => box(id).to.map((n: number, i: number) => n - box(id).from[i])

  it('keeps single things by themselves, which come in again in their size, as they stood to each other', async () => {
    stage.carryOut({ do: 'put_on', id: '2', on: '1' })
    const was = [middle('1'), middle('2')]
    const made = (await stage.model({ excerpt: true }, [cabinet, can]))!
    expect(made.names).toEqual(['Cabinet', 'Can'])
    await write('kept.glb', made.mesh)
    // `measureless`, as every favourite is asked for: its size is its own.
    const { about, place } = await stage.openCard({ url: 'kept.glb', title: 'x', origin: '', measureless: true })
    expect(about).toEqual({ excerpt: true })
    const [body, top] = place({ x: 6, y: 0, z: -4 })
    expect([body!.title, body!.parts.length, top!.title]).toEqual(['Cabinet', 2, 'Can'])
    extent(body!.id).forEach((n: number, i: number) => expect(n).toBeCloseTo(extent('1')[i], 3))
    const now = [middle(body!.id), middle(top!.id)]
    now[0]!.forEach((n: number, i: number) => expect(now[1]![i] - n).toBeCloseTo(was[1]![i] - was[0]![i], 3))
    expect((box(body!.id).from[0] + box(body!.id).to[0]) / 2).toBeCloseTo(6, 1)
    expect(box(body!.id).from[1]).toBeCloseTo(0)
    // Where there is room, both stand free of everything that is there.
    stage.carryOut({ do: 'remove', id: [body!.id, top!.id] })
    const [next] = (await stage.openCard({ url: 'kept.glb', title: 'x', origin: '' })).place()
    for (const id of ['1', '2', chair.id]) {
      const [a, b] = [box(id), box(next!.id)]
      expect(a.to[0] <= b.from[0] + 1e-6 || a.from[0] >= b.to[0] - 1e-6 || a.to[2] <= b.from[2] + 1e-6 || a.from[2] >= b.to[2] - 1e-6).toBe(true)
    }
  })

  it('leaves as one model of what is there, and opens from it as it stood', async () => {
    stage.carryOut({ do: 'turn', id: '1', degrees: 30 })
    stage.carryOut({ do: 'turn', id: '1.2', degrees: 20, axis: [1, 0, 0] })
    stage.carryOut({ do: 'size', id: '1.2', factor: [0.5, 1, 2] })
    stage.carryOut({ do: 'remove', id: '2' })
    stage.setHidden(chair, true)
    const was = { body: box('1.1'), drawer: box('1.2') }
    const made = (await stage.model({ from: ['/a.glb'] }))!
    expect(made.names).toEqual(['Cabinet'])
    await write('scene.glb', made.mesh)
    stage.carryOut({ do: 'remove', id: '1' })
    const { about, place } = await stage.openCard({ url: 'scene.glb', title: 'x', origin: '', measureless: true })
    expect(about).toEqual({ from: ['/a.glb'] })
    const [back, ...more] = place('there')
    expect(more).toEqual([])
    expect([back!.title, back!.origin, back!.parts.map((p) => p.title)]).toEqual(['Cabinet', '', ['Body', 'Drawer']])
    const near = (a: number[], b: number[]) => a.forEach((n, i) => expect(n).toBeCloseTo(b[i]!, 4))
    for (const [part, then] of [[back!.parts[0]!, was.body], [back!.parts[1]!, was.drawer]] as const) {
      near(box(part.id).from, then.from)
      near(box(part.id).to, then.to)
    }
    // A file that is no scene of the window is one thing, as before.
    const one = await stage.openCard({ url: CAN, title: 'Can 2', origin: '' })
    expect(one.about).toBeUndefined()
    expect(one.place().map((p) => p.title)).toEqual(['Can 2'])
  })

  it('leaves a hidden thing in the scene', () => {
    const before = stage.describe()
    stage.setHidden(cabinet, true)
    expect(stage.list()[0]!.hidden).toBe(true)
    expect(stage.describe()).toEqual(before)
  })

  const picture = { url: '/p.png', title: 'Fox', origin: 'a model', flat: 'image' as const, measureless: true }
  async function picked() {
    vi.stubGlobal('fetch', async () => ({ ok: true, blob: async () => new Blob(), headers: new Headers() }))
    vi.stubGlobal('URL', Object.assign(class extends URL {}, { createObjectURL: () => 'blob:', revokeObjectURL: () => {} }))
    const enter = await stage.open(picture)
    return (at?: Parameters<typeof enter>[0]) => enter(at)[0]!
  }

  it('stands a picture upright where it was let go, its longest side one metre', async () => {
    const fox = (await picked())({ x: 3, y: 0, z: 1 })
    expect(box(fox.id)).toMatchObject({ from: [2.5, 0, 1], to: [3.5, 0.5, 1], front: [0, 1], flat: 'image' })
    const again = (await stage.bring(JSON.parse(JSON.stringify(stage.keep())).things.at(-1)))()
    expect({ ...box(again.id), id: fox.id }).toEqual(box(fox.id))
    // What was built in its place is no sheet.
    stage.carryOut({ do: 'alter', id: fox.id, parts: [{ ...FOOT, instead_of: fox.id }] })
    expect(box(fox.id).flat).toBeUndefined()
  })

  it('turns a picture that comes in to whoever looks, in a quarter turn', async () => {
    stage.goBack({ at: [8, 1, 1], target: [0, 1, 0] })
    const fox = (await picked())()
    expect(box(fox.id).front).toEqual([1, 0])
  })

  it('says with what the server refused a picture', async () => {
    vi.stubGlobal('fetch', async () => ({ ok: false, status: 404 }))
    await expect(stage.open(picture)).rejects.toMatchObject({ message: 'HTTP 404', response: { status: 404 } })
  })

  it('finds the place under a pointer: on what lies level there, else on the floor', () => {
    canvas.getBoundingClientRect = () => ({ left: 0, top: 0, width: 800, height: 600 }) as DOMRect
    stage.goBack({ at: [0, 6, 6], target: [0, 0, 0] })
    stage.carryOut({ do: 'place', id: '1', x: 0, z: 0 })
    const middle = { clientX: 400, clientY: 300 }
    // Over the front of the cabinet: the floor before it.
    expect(stage.spotAt(middle)!.z).toBeGreaterThan(box('1').to[2])
    expect(stage.spotAt(middle)!.y).toBe(0)
    expect(stage.spotAt({ clientX: 400, clientY: 100 })!.y).toBeCloseTo(box('1').to[1])
    stage.goBack({ at: [0, 1, 6], target: [0, 1, 0] })
    expect(stage.spotAt({ clientX: 780, clientY: 10 })).toBeNull()
  })

  it('finds room for a thing that comes in', async () => {
    const ladder = await stage.add({ url: 'ladder:1,1,1@0,0,0', title: 'Ladder', origin: '' })
    const [a, others] = [box(ladder.id), ['1', '2', '3'].map(box)]
    for (const b of others) {
      const apart = a.to[0] <= b.from[0] || a.from[0] >= b.to[0] || a.to[2] <= b.from[2] || a.from[2] >= b.to[2]
      expect(apart).toBe(true)
    }
  })
})
