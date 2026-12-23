/* eslint-disable @typescript-eslint/no-explicit-any -- three carries no types here */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import * as THREE from 'three'
import { createScene3dView } from '../useScene3dView'

/* The gestures over the real controls of three.js: which ones turn the view and
   which ones shift it. */
let host: HTMLElement
let canvas: HTMLCanvasElement
let view: ReturnType<typeof createScene3dView>

beforeEach(() => {
  host = document.body.appendChild(document.createElement('div'))
  canvas = host.appendChild(document.createElement('canvas'))
  Object.defineProperties(canvas, { clientWidth: { value: 800 }, clientHeight: { value: 600 } })
  Object.assign(canvas, { setPointerCapture() {}, releasePointerCapture() {} })
  view = createScene3dView(host, canvas, () => {})
  view.resize(800, 600)
})
afterEach(() => {
  view.dispose()
  host.remove()
})

const send = (type: string, x: number, more: object) =>
  canvas.dispatchEvent(Object.assign(new MouseEvent(type, { bubbles: true, cancelable: true, clientX: x, clientY: 100, ...more }), {
    pointerId: 1, pointerType: 'mouse',
  }))
/** What a drag with these buttons does, each pressed after the one before. */
function drag(buttons: number[], more: object = {}) {
  const was = view.keep()
  let held = 0
  buttons.forEach((button, n) => {
    held |= [1, 4, 2][button]!
    // The second button is told of by a movement, as browsers do.
    send(n ? 'pointermove' : 'pointerdown', 100, { button, buttons: held, ...more })
  })
  for (const x of [130, 160]) send('pointermove', x, { button: -1, buttons: held, ...more })
  send('pointerup', 160, { button: buttons[0], buttons: 0, ...more })
  const is = view.keep()
  const far = (a: number[], b: number[]) => Math.hypot(...a.map((n, i) => n - b[i]!)) > 0.01
  return far(is.target, was.target) ? 'shifts' : far(is.at, was.at) ? 'turns' : 'nothing'
}
const LEFT = 0, MIDDLE = 1, RIGHT = 2

describe('the eye that is handed to another renderer', () => {
  it('sees what the window sees, beside a panel too', () => {
    view.dispose()
    view = createScene3dView(host, canvas, () => {}, () => 0.3)
    view.resize(800, 600)
    view.look(new THREE.Box3(new THREE.Vector3(-3, 0, -1), new THREE.Vector3(3, 1, 1)), 'first')
    const { matrix, fov, shift } = view.eye()
    const other = new THREE.PerspectiveCamera(fov, 800 / 600, 0.1, 100)
    // A lens that is shifted by a share of the height, as Blender's is.
    other.projectionMatrix.elements[8] += (2 * shift) / other.aspect
    other.matrixWorldInverse.copy(new THREE.Matrix4().fromArray(matrix).invert())
    for (const corner of [[-3, 0, 1], [3, 1, -1], [0, 0.5, 0]]) {
      const seen = new THREE.Vector3(...corner).project(view.camera)
      const same = new THREE.Vector3(...corner).applyMatrix4(other.matrixWorldInverse).applyMatrix4(other.projectionMatrix)
      expect([same.x, same.y]).toEqual([expect.closeTo(seen.x, 5), expect.closeTo(seen.y, 5)])
    }
    expect(shift).not.toBe(0)
  })
})

describe('the focal length', () => {
  const { degToRad } = THREE.MathUtils

  it('is counted along the longer side of a frame 36 millimetres wide, as Blender counts it, and goes with a kept view', () => {
    view.setLens(40)
    const across = 2 * Math.atan(18 / 40)
    expect(degToRad(view.camera.fov)).toBeCloseTo(2 * Math.atan(Math.tan(across / 2) / (800 / 600)), 6)
    expect(view.eye().lens).toBe(40)
    view.resize(600, 800)
    expect(degToRad(view.camera.fov)).toBeCloseTo(across, 6)
    const kept = view.keep()
    view.setLens(300)
    expect(view.lens()).toBe(200)
    view.goBack(kept)
    expect(view.lens()).toBe(40)
  })

  it('places a camera for another renderer where the window has its own', () => {
    view.look(new THREE.Box3(new THREE.Vector3(-3, 0, -1), new THREE.Vector3(3, 1, 1)), 'left')
    view.tick()
    const placed = view.placeOf(view.camera.position, view.target())
    expect(placed).toEqual(view.eye().matrix.map((n) => expect.closeTo(n, 5)))
  })
})

describe('what comes in while the view is on its way', () => {
  const box = (x: number, size: number) =>
    new THREE.Box3(new THREE.Vector3(x - size, 0, -size), new THREE.Vector3(x + size, size, size))

  it('ends where all of it is seen', () => {
    view.look(box(0, 1), 'first')
    // A house, and at once a hen before it.
    view.show(box(0, 8))
    const { at } = view.keep()
    view.show(box(0, 0.2))
    expect(view.keep().at).toEqual(at)
    view.show(box(20, 8))
    expect(new THREE.Vector3(...view.keep().at).length()).toBeGreaterThan(new THREE.Vector3(...at).length())
  })
})

describe('what a panel covers', () => {
  /** Where a box lies across the picture, from 0 to 1. */
  const across = (box: any) => {
    view.camera.updateMatrixWorld()
    const at = [box.min.x, box.max.x].flatMap((x) => [box.min.y, box.max.y].flatMap((y) =>
      [box.min.z, box.max.z].map((z) => (new THREE.Vector3(x, y, z).project(view.camera).x + 1) / 2)))
    return [Math.min(...at), Math.max(...at)]
  }
  const BOX = new THREE.Box3(new THREE.Vector3(-3, 0, -1), new THREE.Vector3(3, 1, 1))

  it.each([[0.3], [-0.3], [0]])('stays free of what is looked at: %s', (under) => {
    view.dispose()
    view = createScene3dView(host, canvas, () => {}, () => under)
    view.resize(800, 600)
    view.look(BOX, 'first')
    const [from, to] = across(BOX)
    expect(from).toBeGreaterThan(Math.max(0, under))
    expect(to).toBeLessThan(1 + Math.min(0, under))
    expect(Math.abs((from! + to!) / 2 - (1 + under) / 2)).toBeLessThan(0.06)
    // Another size of the window leaves it there.
    view.resize(1000, 600)
    expect(across(BOX)[0]).toBeGreaterThan(Math.max(0, under))
  })
})

describe('the gestures of the 3D window', () => {
  it.each([
    ['the left button', [LEFT], {}, 'turns'],
    ['the right button', [RIGHT], {}, 'shifts'],
    ['the middle button', [MIDDLE], {}, 'shifts'],
    ['the left button and then the right one', [LEFT, RIGHT], {}, 'shifts'],
    ['the right button and then the left one', [RIGHT, LEFT], {}, 'shifts'],
    ['the left button with Shift', [LEFT], { shiftKey: true }, 'shifts'],
    ['the right button with Ctrl, as a Mac sends it', [RIGHT], { ctrlKey: true }, 'shifts'],
  ])('%s: %s %s', (_, buttons, more, does) => {
    expect(drag(buttons, more)).toBe(does)
  })

  it('shifts with every drag while that is switched on', () => {
    view.shifting(true)
    expect([drag([LEFT]), drag([LEFT], { shiftKey: true })]).toEqual(['shifts', 'shifts'])
  })

  /** Two seconds of pictures: what was begun runs out. */
  function runOut() {
    let now = performance.now()
    const clock = vi.spyOn(performance, 'now').mockImplementation(() => (now += 16))
    for (let n = 0; n < 120; n++) view.tick()
    clock.mockRestore()
  }
  /** What a row of wheel events does: each one moves by these pixels. */
  function roll(events: { deltaX?: number; deltaY: number; wheelDeltaY?: number; deltaMode?: number; ctrlKey?: boolean }[]) {
    const was = view.keep()
    for (const { wheelDeltaY, ...one } of events) {
      canvas.dispatchEvent(Object.assign(new WheelEvent('wheel', { bubbles: true, cancelable: true, clientX: 400, clientY: 300, ...one }), { wheelDeltaY }))
    }
    runOut()
    const is = view.keep()
    const far = (k: 'at' | 'target') => new THREE.Vector3(...is[k]).sub(new THREE.Vector3(...was[k]))
    if (far('target').length() < 0.01 && far('at').length() < 0.01) return 'nothing'
    return far('target').distanceTo(far('at')) < 0.01 ? 'shifts' : 'zooms'
  }
  const swipe = (deltaY: number, deltaX = 0) => ({ deltaX, deltaY, wheelDeltaY: -3 * deltaY })
  it.each([
    ['two fingers on a trackpad', [swipe(2), swipe(14, 3), swipe(40), swipe(9)], 'shifts'],
    ['two fingers to the side', [swipe(0, 20), swipe(0, 30)], 'shifts'],
    ['a swipe on a page that is zoomed', [{ deltaY: 1.818, wheelDeltaY: -6 }, { deltaY: 18.18, wheelDeltaY: -60 }], 'shifts'],
    ['a swipe with Ctrl, as a pinch arrives', [{ ...swipe(4), ctrlKey: true }], 'zooms'],
    ['the wheel of a mouse', [{ deltaY: 120, wheelDeltaY: -120 }], 'zooms'],
    ['the wheel of a mouse on a Mac', [{ deltaY: 4.000244140625, wheelDeltaY: -12 }, { deltaY: 40, wheelDeltaY: -120 }], 'zooms'],
    ['the wheel of a mouse in lines', [{ deltaY: 3, deltaMode: 1 }], 'zooms'],
  ])('%s', (_, events, does) => {
    expect(roll(events)).toBe(does)
  })

  it('looks further to a side by the keys', () => {
    const was = view.keep()
    view.slide(0.2, 0)
    runOut()
    expect(view.keep().target[0]!).toBeGreaterThan(was.target[0]! + 0.1)
    expect(view.keep().target[1]!).toBeCloseTo(was.target[1]!, 2)
  })

  it('turns again once that is switched off', () => {
    view.shifting(true)
    view.shifting(false)
    expect(drag([LEFT])).toBe('turns')
  })

  it('sees the whole of a thing in the square in the middle of the picture', () => {
    const box = new THREE.Box3(new THREE.Vector3(3, 0, 3), new THREE.Vector3(4, 2, 3.2))
    const eye = view.portrait(box)
    for (const x of [3, 4]) for (const y of [0, 2]) for (const z of [3, 3.2]) {
      const p = new THREE.Vector3(x, y, z).project(eye) as any
      expect(Math.abs(p.x * (800 / 600))).toBeLessThan(1)
      expect(Math.abs(p.y)).toBeLessThan(1)
    }
    expect(view.keep().target).toEqual([0, 0.6, 0])
  })
})
