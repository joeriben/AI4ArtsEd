/**
 * Where a thing is put down on the floor of the 3D window
 * (composables/useScene3dStage.ts). In metres, on the plane the things stand
 * on: `x` to one side, `z` towards the front, as three counts them.
 *
 * Distances and free room are worked out here and not by the language model.
 * It names the relation ("beside the chair, on the left"), and a sum it can get
 * wrong does not arise. It is also what took its answers from minutes to
 * seconds (2026-12-16).
 */
import { findFreeSpot } from '@/composables/useFreeSpot'

/** The ground a thing covers: the middle of it, and its extent. */
export interface Footprint {
  x: number
  z: number
  w: number
  d: number
}

export type Side = 'left' | 'right' | 'front' | 'behind'
/** How the person sees the scene: two directions along the floor, as [x, z]. */
export interface Viewer {
  right: [number, number]
  toward: [number, number]
}

/** Room left between two things, in metres. */
export const GAP = 0.1
/** How far around the place asked for a thing is looked for room, beside its
 *  own length. */
const REACH = 6

const corner = (f: Footprint) => ({ x: f.x - f.w / 2, y: f.z - f.d / 2, w: f.w, h: f.d })

function overlaps(a: Footprint, b: Footprint, gap: number) {
  return Math.abs(a.x - b.x) < (a.w + b.w) / 2 + gap && Math.abs(a.z - b.z) < (a.d + b.d) / 2 + gap
}

/** The free place nearest to `near` for a thing of this size. */
export function roomFor(size: { w: number; d: number }, taken: Footprint[], near: { x: number; z: number }) {
  const side = Math.max(size.w, size.d)
  const reach = REACH + side
  const spot = findFreeSpot(
    { x: near.x - reach, y: near.z - reach, w: 2 * reach, h: 2 * reach },
    taken.map(corner),
    size.w,
    size.d,
    { gap: GAP, step: Math.max(GAP, side / 40), near: { x: near.x - size.w / 2, y: near.z - size.d / 2 } },
  )
  return { x: spot.x + size.w / 2, z: spot.y + size.d / 2 }
}

/** The place beside `base`, on the side the person sees. Where something stands
 *  there already, further out in the same direction; where that direction is
 *  full, the nearest free place to the one asked for. */
export function placeBeside(
  base: Footprint,
  size: { w: number; d: number },
  side: Side,
  viewer: Viewer,
  others: Footprint[],
) {
  const [dx, dz] = side === 'left' || side === 'right' ? viewer.right : viewer.toward
  const sign = side === 'left' || side === 'behind' ? -1 : 1
  const reach = (f: { w: number; d: number }) => (Math.abs(dx) * f.w + Math.abs(dz) * f.d) / 2
  const start = reach(base) + reach(size) + GAP
  const at = (far: number) => ({ x: base.x + sign * dx * far, z: base.z + sign * dz * far })
  for (let far = start; far <= start + REACH; far += 0.05) {
    const place = { ...at(far), w: size.w, d: size.d }
    if (!others.some((o) => overlaps(place, o, 0)) && !overlaps(place, base, 0)) return at(far)
  }
  return roomFor(size, [base, ...others], at(start))
}

/** The place of the nth of several that stand around `base`, the first of them in
 *  front of it, each as near to it as its size and what stands there allow. */
export function placeAround(
  base: Footprint,
  size: { w: number; d: number },
  n: number,
  of: number,
  { right, toward }: Viewer,
  others: Footprint[],
) {
  const turn = (2 * Math.PI * n) / of
  const dx = toward[0] * Math.cos(turn) + right[0] * Math.sin(turn)
  const dz = toward[1] * Math.cos(turn) + right[1] * Math.sin(turn)
  const clear = (along: number, reach: number) => (Math.abs(along) < 1e-6 ? Infinity : (reach / 2 + GAP) / Math.abs(along))
  const start = Math.min(clear(dx, base.w + size.w), clear(dz, base.d + size.d))
  const at = (far: number) => ({ x: base.x + dx * far, z: base.z + dz * far })
  for (let far = start; far <= start + REACH; far += 0.05) {
    if (!others.some((o) => overlaps({ ...at(far), ...size }, o, 0))) return at(far)
  }
  return roomFor(size, [base, ...others], at(start))
}

/** The place on top of `base`: the middle of it, or, where something stands
 *  there, the nearest place to the middle that is free. `level` says whether a
 *  point of the top lies as high as the middle. Where the thing is larger than
 *  the top, or the top is full, it is the middle after all. */
export function roomOn(
  base: Footprint,
  size: { w: number; d: number },
  standing: Footprint[],
  level: (x: number, z: number) => boolean,
) {
  const step = 0.05
  const i = Math.max(0, Math.floor((base.w - size.w) / 2 / step))
  const j = Math.max(0, Math.floor((base.d - size.d) / 2 / step))
  const places: { x: number; z: number; far: number }[] = []
  for (let a = -i; a <= i; a++) {
    for (let b = -j; b <= j; b++) places.push({ x: base.x + a * step, z: base.z + b * step, far: a * a + b * b })
  }
  places.sort((p, q) => p.far - q.far)
  const free = places.find((p) =>
    !standing.some((s) => overlaps({ ...p, w: size.w, d: size.d }, s, 0)) && (p.far === 0 || level(p.x, p.z)))
  return { x: free?.x ?? base.x, z: free?.z ?? base.z }
}
