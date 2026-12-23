/**
 * How the 3D window is looked into (composables/useScene3dStage.ts): the
 * camera, the gestures that turn, shift and zoom the view, and the ways to a
 * view that has a name. It moves nothing in the scene.
 *
 * Drag turns the view. The right or middle button shifts it, alone, beside the
 * left one and whatever key is held with it; so do Shift and drag, two fingers,
 * and every drag while `shifting` is on. So does a swipe of two fingers on a
 * trackpad, as on every table of the platform (composables/usePanZoom.ts). The
 * wheel of a mouse and a pinch zoom towards the pointer.
 *
 * The FOCAL LENGTH is counted as on a camera with a frame 36 millimetres along
 * its longer side, as Blender counts it, so that the file Blender is handed sees
 * what the window sees. It goes along with a view that is kept.
 */
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { createSwipe } from '@/lib/wheelSwipe'
import type { Viewer } from '@/lib/scene3dSpace'

/* eslint-disable @typescript-eslint/no-explicit-any -- three carries no types here */

export type From = 'front' | 'back' | 'left' | 'right' | 'top'
const FROM: Record<From, [number, number, number]> = {
  front: [0, 0, 1], back: [0, 0, -1], left: [-1, 0, 0], right: [1, 0, 0],
  // A breath in front of straight above: from there "up" in the picture is
  // where the scene goes back.
  top: [0, 1, 0.001],
}
/** The view the window opens with: from the front, a little from the side. */
const FIRST = [0.28, 0.24, 1] as const

const NEAREST = 0.08
const FARTHEST = 160
/** How long the way to another view takes, in milliseconds. */
const FLIGHT = 280
/** The focal length the window opens with, and the least and the most, in
 *  millimetres. With 40 the window shows about what it showed before the focal
 *  length could be set, on a picture three wide and two high. */
export const LENS = { first: 40, least: 12, most: 200 } as const
const lensIn = (mm: number) => THREE.MathUtils.clamp(mm, LENS.least, LENS.most)

const round = (n: number) => Math.round(n * 1000) / 1000

/** Where a scene is looked at from, and where to, as it is kept. */
export interface KeptView {
  at: number[]
  target: number[]
  /** Millimetres. A view kept before 2026-12-20 has none. */
  lens?: number
}

/** `covered` is the share of the picture that a panel lies over, from its left
 *  edge, or below zero from its right one. */
export function createScene3dView(
  host: HTMLElement,
  canvas: HTMLCanvasElement,
  redraw: () => void,
  covered: () => number = () => 0,
) {
  const camera = new THREE.PerspectiveCamera(34, 1, 0.01, 5000)
  camera.filmGauge = 36
  let lens: number = LENS.first
  camera.setFocalLength(lens)
  camera.position.set(1.5, 1.75, 5.9)
  const orbit = new OrbitControls(camera, canvas)
  orbit.target.set(0, 0.6, 0)
  orbit.enableDamping = true
  const DAMPING = orbit.dampingFactor
  orbit.maxPolarAngle = Math.PI / 2 - 0.02
  orbit.minDistance = NEAREST
  orbit.maxDistance = FARTHEST
  orbit.zoomToCursor = true
  // The wheel moves the camera at once and says so here alone: the next
  // `update()` in the drawing loop finds nothing left to do.
  orbit.addEventListener('change', () => { reach(); redraw() })
  orbit.addEventListener('start', () => { flight = null })

  /** The camera tells depths apart the better, the farther off it begins to see:
   *  from afar, layers of a millimetre would flicker through one another. */
  function reach() {
    const near = THREE.MathUtils.clamp(camera.position.distanceTo(orbit.target) / 300, 0.01, 0.5)
    if (Math.abs(near / camera.near - 1) < 0.1) return
    camera.near = near
    camera.updateProjectionMatrix()
  }

  // Three counts one notch of a wheel as 5 percent. A trackpad sends a long row
  // of small steps, and at that rate they come to nothing that can be seen.
  // Two fingers on the glass are followed as they are.
  const WHEEL = 2.6
  orbit.zoomSpeed = WHEEL
  const touches = new Set<number>()
  const ended = (e: PointerEvent) => { touches.delete(e.pointerId) }
  let shifts = false
  const { PAN, ROTATE } = THREE.MOUSE
  const began = (e: PointerEvent) => {
    if (e.pointerType === 'touch') touches.add(e.pointerId)
    orbit.zoomSpeed = e.pointerType === 'touch' ? 1 : WHEEL
    // With a modifier key held the controls do the other one of the two. Ctrl
    // and a press is the right button of a Mac.
    const shift = e.ctrlKey || e.metaKey || e.shiftKey ? ROTATE : PAN
    orbit.mouseButtons = { LEFT: shifts ? shift : ROTATE, MIDDLE: shift, RIGHT: shift }
  }
  /** A button that comes to one held already sends no press of its own, only a
   *  movement with both: the turn becomes a shift from there on. */
  const RESTING = -1
  const TURNING = 0
  const SHIFTING = 2
  const joined = (e: PointerEvent) => {
    if (e.pointerType === 'touch' || !(e.buttons & 6) || orbit.state !== TURNING) return
    orbit.state = SHIFTING
    orbit._handleMouseDownPan(e)
  }
  const swipes = createSwipe()
  const wheeled = (e: WheelEvent) => {
    orbit.zoomSpeed = WHEEL
    // Over the panels it rolls what is in them.
    if (e.target !== canvas) return
    if (!swipes(e) || !orbit.enabled || orbit.state !== RESTING) return
    e.preventDefault()
    e.stopPropagation()
    shift(-e.deltaX, -e.deltaY)
  }
  /** Moves the picture by so many pixels. */
  function shift(x: number, y: number) {
    flight = null
    orbit._pan(x, y)
    redraw()
  }
  // Before the controls, which listen on the canvas itself.
  host.addEventListener('pointerdown', began, true)
  host.addEventListener('pointermove', joined, true)
  window.addEventListener('pointerup', ended, true)
  window.addEventListener('pointercancel', ended, true)
  host.addEventListener('wheel', wheeled, { capture: true, passive: false })

  // Safari sends a pinch on the trackpad as gestures of its own and as no
  // wheel. With two fingers on the glass it sends them too, beside the pointers
  // the controls follow already.
  let spread = 1
  canvas.addEventListener('gesturestart', (e) => { e.preventDefault(); spread = 1 })
  canvas.addEventListener('gesturechange', (e) => {
    e.preventDefault()
    const { scale } = e as Event & { scale: number }
    if (!touches.size && scale > 0) {
      flight = null
      camera.position.copy(nearer(spread / scale))
      orbit.update()
      redraw()
    }
    spread = scale
  })

  /** The place on the line of sight this many times as far from its target. */
  function nearer(times: number) {
    const away = camera.position.clone().sub(orbit.target)
    const far = THREE.MathUtils.clamp(away.length() * times, NEAREST, FARTHEST)
    return away.setLength(far).add(orbit.target)
  }

  // ── On the way ────────────────────────────────────────────────────────────

  let flight: {
    at: any; target: any; aside: number; lens: number
    toAt: any; toTarget: any; toAside: number; toLens: number; since: number
  } | null = null

  /** The focal length, at once. The upright angle follows from it and from the
   *  shape of the picture. */
  function setLens(mm: number) {
    lens = lensIn(mm)
    camera.setFocalLength(lens)
    setAside(aside)
  }

  /** How far the middle of what is looked at stands beside the middle of the
   *  picture, as a share of its width. Set by looking at something, so that no
   *  panel covers it; a panel that opens later moves nothing. */
  let aside = 0
  function setAside(to: number) {
    aside = to
    const { aspect } = camera
    if (to) camera.setViewOffset(aspect, 1, -to * aspect, 0, aspect, 1)
    else camera.clearViewOffset()
  }

  function fly(at: any, target: any, now = false, toAside = aside, toLens = lens) {
    if (now || window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
      flight = null
      setAside(toAside)
      if (toLens !== lens) setLens(toLens)
      camera.position.copy(at)
      orbit.target.copy(target)
      orbit.update()
      camera.updateMatrixWorld()
    } else {
      flight = {
        at: camera.position.clone(), target: orbit.target.clone(), aside, lens,
        toAt: at, toTarget: target, toAside, toLens: lensIn(toLens), since: performance.now(),
      }
    }
    redraw()
  }

  /** Once per picture. A turn runs out in the same time on every machine, and
   *  not in the same number of pictures. */
  let ticked = performance.now()
  function tick() {
    const pictures = ((performance.now() - ticked) / 1000) * 60
    ticked = performance.now()
    orbit.dampingFactor = 1 - (1 - DAMPING) ** pictures
    if (flight) {
      const done = Math.min(1, (performance.now() - flight.since) / FLIGHT)
      const soft = 1 - (1 - done) ** 3
      camera.position.lerpVectors(flight.at, flight.toAt, soft)
      orbit.target.lerpVectors(flight.target, flight.toTarget, soft)
      if (flight.aside !== flight.toAside) setAside(flight.aside + (flight.toAside - flight.aside) * soft)
      if (flight.lens !== flight.toLens) setLens(flight.lens * (flight.toLens / flight.lens) ** soft)
      if (done === 1) flight = null
      redraw()
    }
    orbit.update()
    camera.updateMatrixWorld()
  }

  // ── Views ─────────────────────────────────────────────────────────────────

  const cornersOf = ({ min, max }: any) => [min.x, max.x].flatMap((x) => [min.y, max.y].flatMap((y) =>
    [min.z, max.z].map((z) => new THREE.Vector3(x, y, z))))

  /** The nearest place in a direction from which the whole of a box is seen in
   *  a field of the picture. `wide` and `high` are its extent, with the height
   *  of the picture as one. */
  function facing(box: any, to: any, wide = camera.aspect, high = 1) {
    to.normalize()
    const right = new THREE.Vector3(0, 1, 0).cross(to).normalize()
    const up = to.clone().cross(right)
    const middle = box.getCenter(new THREE.Vector3())
    const half = Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2) * 0.8
    const far = Math.max(0.2, ...cornersOf(box).map((corner) => {
      corner.sub(middle)
      return corner.dot(to) + Math.max(Math.abs(corner.dot(up)) / high, Math.abs(corner.dot(right)) / wide) / half
    }))
    return { at: middle.clone().addScaledVector(to, Math.min(far, FARTHEST)), middle }
  }
  const here = () => camera.position.clone().sub(orbit.target)

  /** The whole of a box, from a side or from where the camera is now. */
  function look(box: any, from?: From | 'first') {
    if (box.isEmpty()) return
    const under = covered()
    const { at, middle } = facing(box, from === undefined
      ? here()
      : new THREE.Vector3(...(from === 'first' ? FIRST : FROM[from])), camera.aspect * (1 - Math.abs(under)))
    fly(at, middle, from === 'first', under / 2)
  }

  /** A camera of its own that sees a box from this side, all of it in the
   *  largest square in the middle of the picture. */
  function portrait(box: any): any {
    const side = Math.min(1, camera.aspect)
    const { at, middle } = facing(box, here(), side, side)
    const eye = camera.clone()
    eye.clearViewOffset()
    eye.position.copy(at)
    eye.lookAt(middle)
    eye.updateMatrixWorld()
    return eye
  }

  /** Steps back along the line of sight until a box is in the picture, so that
   *  what a message changed is seen. What is too large for that line is looked
   *  at itself, from the same direction. On a way that has begun, what counts is
   *  what will be seen from its end: things come in faster than the view moves. */
  function show(box: any) {
    if (box.isEmpty()) return
    const corners = cornersOf(box)
    const now = { at: camera.position.clone(), target: orbit.target.clone(), aside }
    if (flight) {
      camera.position.copy(flight.toAt)
      orbit.target.copy(flight.toTarget)
      setAside(flight.toAside)
      camera.lookAt(orbit.target)
    }
    const was = camera.position.clone()
    const under = covered()
    const [left, right] = [-0.95 + 2 * Math.max(0, under), 0.95 + 2 * Math.min(0, under)]
    const seen = () => {
      camera.updateMatrixWorld()
      return corners.every((c) => {
        const p = c.clone().project(camera)
        // The upper edge of the picture lies under the tools.
        return p.x > left && p.x < right && p.y < 0.8 && p.y > -0.95 && p.z < 1
      })
    }
    let found = seen()
    for (let times = 1.05; !found && was.distanceTo(orbit.target) * times < FARTHEST; times *= 1.05) {
      camera.position.copy(was.clone().sub(orbit.target).multiplyScalar(times).add(orbit.target))
      found = seen()
    }
    const to = found
      ? { at: camera.position.clone(), middle: orbit.target.clone(), aside }
      : { ...facing(box, here(), camera.aspect * (1 - Math.abs(under))), aside: under / 2 }
    camera.position.copy(now.at)
    orbit.target.copy(now.target)
    setAside(now.aside)
    camera.lookAt(orbit.target)
    camera.updateMatrixWorld()
    if (!found || !to.at.equals(was)) fly(to.at, to.middle, false, to.aside)
  }

  const zoom = (times: number) => fly(nearer(times), orbit.target.clone())

  /** The view as it is, or the one it is on the way to. */
  const keep = (): KeptView => ({
    at: (flight?.toAt ?? camera.position).toArray().map(round),
    target: (flight?.toTarget ?? orbit.target).toArray().map(round),
    lens: round(flight?.toLens ?? lens),
  })
  /** A kept view, at once, or on the way there. */
  const goBack = ({ at, target, lens: mm }: KeptView, now = true) =>
    fly(new THREE.Vector3().fromArray(at), new THREE.Vector3().fromArray(target), now, aside, mm ?? lens)

  /** The camera where a travel has it at one moment, without a way there and
   *  without the controls: they would carry on what a hand began before. */
  function pose(at: any, target: any, mm: number) {
    flight = null
    camera.position.copy(at)
    orbit.target.copy(target)
    if (mm !== lens) setLens(mm)
    camera.lookAt(target)
    camera.updateMatrixWorld()
    reach()
  }

  /** Two directions along the floor, as the person sees the scene. */
  function viewer(): Viewer {
    const right = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 0).setY(0).normalize()
    return { right: [round(right.x), round(right.z)], toward: [round(-right.z), round(right.x)] }
  }

  /** The camera as it is, for a renderer that is not three's. */
  function eye() {
    camera.updateMatrixWorld()
    return {
      matrix: camera.matrixWorld.toArray() as number[],
      fov: camera.fov as number,
      shift: camera.view?.enabled ? camera.view.offsetX as number : 0,
      lens,
    }
  }

  /** Where a camera at this place, looking there, stands, for a renderer that
   *  is not three's: the world matrix, column by column. */
  function placeOf(at: any, target: any): number[] {
    const other = new THREE.Object3D()
    other.up.copy(camera.up)
    other.position.copy(at)
    other.updateMatrixWorld()
    // A camera looks along its own -z, as three's lookAt has it for cameras alone.
    other.quaternion.setFromRotationMatrix(new THREE.Matrix4().lookAt(other.position, target, other.up))
    other.updateMatrixWorld()
    return other.matrixWorld.toArray().map((n: number) => Number(n.toFixed(6)))
  }

  function resize(width: number, height: number) {
    camera.aspect = width / height
    camera.setFocalLength(lens)
    setAside(aside)
    camera.updateProjectionMatrix()
    redraw()
  }

  function dispose() {
    window.removeEventListener('pointerup', ended, true)
    window.removeEventListener('pointercancel', ended, true)
    orbit.dispose()
  }

  return {
    camera, look, show, portrait, zoom, viewer, eye, keep, goBack, pose, placeOf, tick, resize, dispose,
    lens: () => lens,
    setLens: (mm: number) => { flight = null; setLens(mm); redraw() },
    /** Looks further to a side, in shares of the height of the picture. */
    slide: (x: number, y: number) => shift(-x * canvas.clientHeight, y * canvas.clientHeight),
    target: () => orbit.target,
    distance: () => camera.position.distanceTo(orbit.target),
    /** Off while a hand holds something in the scene. */
    follow: (on: boolean) => { orbit.enabled = on },
    /** Whether a drag, and one finger, shifts the view in place of turning it. */
    shifting: (on: boolean) => {
      shifts = on
      orbit.touches.ONE = on ? THREE.TOUCH.PAN : THREE.TOUCH.ROTATE
    },
  }
}
