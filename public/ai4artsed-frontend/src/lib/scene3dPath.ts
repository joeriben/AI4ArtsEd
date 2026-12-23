/**
 * The way the camera of the 3D window travels (components/Scene3dEditor.vue,
 * 2026-12-20): through views somebody kept, one after the other, in a time that
 * is set. Each stretch between two of them takes the same share of that time.
 * The camera sets out and comes to rest slowly, and passes the views between
 * without stopping.
 *
 * Where it looks from, where it looks to and its focal length each follow a
 * curve through the kept views (cubic, with the tangents of Catmull and Rom).
 * A tangent is no longer than the shorter of the two stretches beside it, so
 * that the camera neither overshoots a view nor wanders off where two views lie
 * close together or in one place. The focal length is counted in its logarithm:
 * from 20 to 40 millimetres takes as long as from 40 to 80. Points are plain
 * numbers: three.js stays in the files useScene3dStage.ts names.
 */

/** A kept view: where the camera is, where it looks, and its focal length. */
export interface Stop {
  at: number[]
  target: number[]
  /** Millimetres, on a frame 36 millimetres along its longer side. */
  lens: number
}

export interface Travel {
  stops: Stop[]
  /** How long the whole way takes. */
  seconds: number
}

/** The time a way may take, and the one it takes until somebody sets one. */
export const SECONDS = { least: 2, most: 60, first: 8 } as const

/** Where the camera is at one moment of the way. */
export interface Shot {
  at: number[]
  target: number[]
  lens: number
}

/** One curve through points with any number of axes, at `u` from 0 to 1. */
function curve(points: number[][]): (u: number) => number[] {
  const last = points.length - 1
  const between = (a: number[], b: number[]) => Math.hypot(...a.map((n, i) => n - b[i]!))
  const tangents = points.map((p, i) => {
    const before = points[Math.max(0, i - 1)]!
    const after = points[Math.min(last, i + 1)]!
    const steps = Math.min(i, 1) + Math.min(last - i, 1)
    const t = after.map((n, k) => (n - before[k]!) / steps)
    const room = Math.min(
      i > 0 ? between(p, before) : Infinity,
      i < last ? between(p, after) : Infinity,
    )
    const long = Math.hypot(...t)
    return long > room ? t.map((n) => (n * room) / long) : t
  })
  return (u) => {
    const along = Math.min(Math.max(u, 0), 1) * last
    const i = Math.min(Math.floor(along), last - 1)
    const s = along - i
    const [h00, h10, h01, h11] = [2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s, -2 * s ** 3 + 3 * s ** 2, s ** 3 - s ** 2]
    const [p0, p1, m0, m1] = [points[i]!, points[i + 1]!, tangents[i]!, tangents[i + 1]!]
    return p0.map((n, k) => h00 * n + h10 * m0[k]! + h01 * p1[k]! + h11 * m1[k]!)
  }
}

/** Where the camera is after so many seconds of the way through these views.
 *  One view alone is a way that stays where it is. */
export function along({ stops, seconds }: Travel): (time: number) => Shot {
  if (!stops.length) throw new Error('a way needs a view to go through')
  if (stops.length === 1) {
    const [only] = stops as [Stop]
    return () => ({ at: [...only.at], target: [...only.target], lens: only.lens })
  }
  const at = curve(stops.map((s) => s.at))
  const target = curve(stops.map((s) => s.target))
  const lens = curve(stops.map((s) => [Math.log(s.lens)]))
  return (time) => {
    const share = Math.min(Math.max(time / seconds, 0), 1)
    const u = (1 - Math.cos(Math.PI * share)) / 2
    return { at: at(u), target: target(u), lens: Math.exp(lens(u)[0]!) }
  }
}

/** How many pictures a way of so many seconds has at so many a second: the
 *  first shows the first view, the last the last one. */
export const picturesOf = (seconds: number, rate: number) => Math.round(seconds * rate) + 1
