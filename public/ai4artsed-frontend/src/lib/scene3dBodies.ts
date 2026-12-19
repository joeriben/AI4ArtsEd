/**
 * Solid bodies of the 3D window (composables/useScene3dStage.ts, 2026-12-19):
 * whether one thing lies in another, and how far something gets on its way
 * before it meets one. Measured on the triangles that are drawn and not on the
 * boxes around them: a chair goes under a table, a hen stands under a tree.
 *
 * A CROWD is what is moved, against everything else. A GRIP is a hand that
 * holds it: it follows the hand as far as there is room, slides along what is
 * in the way, and climbs what lies flat on the floor, such as a carpet. What
 * lies flat itself goes under everything that stands.
 *
 * Nothing falls here. What is moved stops; what it meets stays where it is.
 */
import * as THREE from 'three'
import { MeshBVH } from 'three-mesh-bvh'

/* eslint-disable @typescript-eslint/no-explicit-any -- three carries no types here */

/** What stands on another touches it. So much of one in the other, from above
 *  or from below, is no meeting. In metres, as everything here. */
const SKIN = 0.002
/** What lies on the floor and is no higher than this, others stand on: a
 *  carpet, the floor of a room. */
export const FLAT = 0.05
/** A sheet without depth counts as a board of this thickness: two planes have
 *  nothing that could lie in the other. */
const THIN = 4 * SKIN
/** How near to its place something is put that met another on its way. */
const FINE = 0.0003
/** The longest way between two looks at whether there is room. */
const STRIDE = [0.01, 0.15] as const
/** How far it is looked whether a way past an obstacle is open. */
const PROBE = 0.01

const STILL = new THREE.Matrix4()
/** Three ways out, along no edge anything is built by. */
const OUT = [[0.31, 0.92, 0.24], [-0.7, 0.2, 0.68], [0.5, -0.3, -0.81]].map((way) => new THREE.Vector3(...way).normalize())

interface Hull {
  mesh: any
  /** What is drawn. */
  geometry: any
  /** What others meet. */
  shape: any
  world: any
  box: any
  soft: boolean
}

/** Looking for two triangles that cross goes through a tree of boxes, built once
 *  for each mesh. It leaves the mesh as it is. */
const trees = new WeakMap<any, MeshBVH>()
function treeOf(geometry: any): MeshBVH {
  const tree = trees.get(geometry) ?? new MeshBVH(geometry, { indirect: true })
  trees.set(geometry, tree)
  return tree
}

function shapeOf(geometry: any, world: any): any {
  const { boundingBox } = geometry
  const size = boundingBox.getSize(new THREE.Vector3()).toArray() as number[]
  const scale = new THREE.Vector3().setFromMatrixScale(world).toArray() as number[]
  if (size.every((side, i) => side * scale[i]! >= THIN)) return geometry
  const middle = boundingBox.getCenter(new THREE.Vector3())
  const board = new THREE.BoxGeometry(...size.map((side, i) => Math.max(side, THIN / scale[i]!)))
  board.translate(middle.x, middle.y, middle.z)
  board.computeBoundingBox()
  return board
}

/** The meshes of an object as they stand now. The leaves of a plant
 *  (`userData.leafy`) give way, its trunk and its pot do not; a plant that is
 *  nothing but leaves is solid after all. */
function hullsOf(object: any): Hull[] {
  let leafy = false
  for (let o = object; o; o = o.parent) leafy ||= !!o.userData?.leafy
  object.updateWorldMatrix(true, true)
  const hulls: Hull[] = []
  object.traverseVisible((mesh: any) => {
    const { geometry, matrixWorld } = mesh
    if (!mesh.isMesh || !geometry.attributes.position?.count || !matrixWorld.determinant()) return
    if (!geometry.boundingBox) geometry.computeBoundingBox()
    const soft = leafy && [mesh.material].flat().every((m: any) => m.transparent || m.alphaTest > 0)
    hulls.push({ mesh, geometry, shape: geometry, world: matrixWorld.clone(), box: null, soft })
  })
  if (hulls.every((hull) => hull.soft)) hulls.forEach((hull) => { hull.soft = false })
  if (hulls.length === 1) hulls[0]!.shape = shapeOf(hulls[0]!.geometry, hulls[0]!.world)
  for (const hull of hulls) hull.box = hull.shape.boundingBox.clone().applyMatrix4(hull.world)
  return hulls
}
/** A point of a mesh that lies in it: a little under its highest one, which
 *  itself may lie on what is over it. */
function innerOf({ shape, world }: Hull): any {
  const { position } = shape.attributes
  const top = new THREE.Vector3(0, -Infinity, 0)
  const point = new THREE.Vector3()
  for (let i = 0; i < position.count; i++) {
    if (point.fromBufferAttribute(position, i).applyMatrix4(world).y > top.y) top.copy(point)
  }
  top.y -= 2 * SKIN
  return top
}
/** Whether a point lies inside of what these meshes enclose: the ways out of it
 *  go through their surface an odd number of times. Between the walls of a room
 *  it is an even one. */
function encloses(hulls: { shape: any; world: any }[], point: any): boolean {
  const odd = OUT.filter((way) => hulls.reduce((times, { shape, world }) => {
    const ray = new THREE.Ray(point.clone(), way.clone()).applyMatrix4(world.clone().invert())
    return times + treeOf(shape).raycast(ray, THREE.DoubleSide).length
  }, 0) % 2)
  return odd.length > 1
}
/** Whether all of one triangle lies on one side of the plane of another. */
function beside(t: any, u: any): boolean {
  const [ax, ay, az] = [t.b.x - t.a.x, t.b.y - t.a.y, t.b.z - t.a.z]
  const [bx, by, bz] = [t.c.x - t.a.x, t.c.y - t.a.y, t.c.z - t.a.z]
  const [nx, ny, nz] = [ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx]
  const side = (p: any) => Math.sign(nx * (p.x - t.a.x) + ny * (p.y - t.a.y) + nz * (p.z - t.a.z))
  const first = side(u.a)
  return first !== 0 && side(u.b) === first && side(u.c) === first
}
/** What lies on another has many triangles near it that do not touch it. Most
 *  are told by their place, long before their edges have to be looked at. */
function cross(t: any, u: any): boolean {
  for (const axis of ['x', 'y', 'z'] as const) {
    if (Math.max(t.a[axis], t.b[axis], t.c[axis]) < Math.min(u.a[axis], u.b[axis], u.c[axis])) return false
    if (Math.max(u.a[axis], u.b[axis], u.c[axis]) < Math.min(t.a[axis], t.b[axis], t.c[axis])) return false
  }
  return !beside(t, u) && !beside(u, t) && t.intersectsTriangle(u)
}
const boxOf = (hulls: Hull[]): any => hulls.reduce((box, hull) => box.union(hull.box), new THREE.Box3())

/** What stands in the way: something, with the mesh that was met, or the
 *  floor. */
export interface Met<W> {
  what: W
  mesh: any
  /** Its highest point. */
  top: number
}
type Stop<W> = Met<W> | 'floor' | null

export interface Other<W> {
  what: W
  object: any
}

export type Crowd<W> = ReturnType<typeof createCrowd<W>>

/** `sunk`: what lies below the floor already may go on there, and no deeper. */
export function createCrowd<W>(moving: any[], others: Other<W>[], { sunk = false } = {}) {
  const own = moving.flatMap(hullsOf)
  const solid = own.filter((hull) => !hull.soft)
  const whole = boxOf(own)
  const bodies = others.map(({ what, object }) => {
    const hulls = hullsOf(object).filter((hull) => !hull.soft)
    return { what, hulls, box: boxOf(hulls), through: false, lean: 1, inner: null as any }
  }).filter(({ hulls }) => hulls.length)
  type Body = (typeof bodies)[number]

  const corners = [whole.min.x, whole.max.x].flatMap((x) => [whole.min.y, whole.max.y].flatMap((y) =>
    [whole.min.z, whole.max.z].map((z) => new THREE.Vector3(x, y, z))))
  const size = whole.isEmpty() ? new THREE.Vector3(1, 1, 1) : whole.getSize(new THREE.Vector3())
  const stride = Math.min(
    THREE.MathUtils.clamp(size.length() / 40, ...STRIDE), Math.max(Math.min(size.x, size.y, size.z) / 2, THIN / 2))

  const moved = new THREE.Matrix4()
  const back = new THREE.Matrix4()
  const toMine = new THREE.Matrix4()
  const reach = new THREE.Box3()
  const all = new THREE.Box3()
  const flat = ({ min, max }: any) =>
    max.y <= FLAT + SKIN && Math.min(max.x - min.x, max.z - min.z) > 4 * (max.y - min.y)
  const crossing = { intersectsTriangles: cross }

  /** The mesh of a body that is crossed by what is moved, held this much higher. */
  function crossed(by: any, body: Body, higher: number): Hull | null {
    for (const mine of solid) {
      moved.multiplyMatrices(by, mine.world)
      moved.elements[13] += higher
      reach.copy(mine.shape.boundingBox).applyMatrix4(moved)
      if (!reach.intersectsBox(body.box) || flat(reach)) continue
      back.copy(moved).invert()
      for (const theirs of body.hulls) {
        if (!reach.intersectsBox(theirs.box)) continue
        toMine.multiplyMatrices(back, theirs.world)
        if (treeOf(mine.shape).bvhcast(treeOf(theirs.shape), toMine, crossing)) return theirs
      }
    }
    return null
  }
  /** What stands on something is free once it is held a skin higher, what hangs
   *  under it or carries it a skin lower. What is in it is so neither way. */
  function meets(by: any, body: Body): Hull | null {
    const met = crossed(by, body, body.lean * SKIN)
    if (!met) return null
    if (crossed(by, body, -body.lean * SKIN)) return met
    body.lean = -body.lean
    return null
  }

  let inner: any = null
  /** Whether one lies in the other as a whole, where no surface is crossed. */
  function inside(by: any, body: Body): boolean {
    if (!solid.length) return false
    reach.copy(boxOf(solid)).applyMatrix4(by)
    // Two that stand on the same floor end at the same height.
    if (body.box.clone().expandByScalar(SKIN).containsBox(reach)) {
      inner ??= solid.map(innerOf).reduce((a, b) => (b.y > a.y ? b : a))
      if (encloses(body.hulls, inner.clone().applyMatrix4(by))) return true
    }
    if (!reach.expandByScalar(SKIN).containsBox(body.box)) return false
    body.inner ??= body.hulls.map(innerOf).reduce((a, b) => (b.y > a.y ? b : a))
    return encloses(solid.map(({ shape, world }) => ({ shape, world: new THREE.Matrix4().multiplyMatrices(by, world) })), body.inner)
  }
  const lies = (by: any, body: Body) => !!meets(by, body) || inside(by, body)

  /** The lowest point of what is moved. */
  function lowest(by: any = STILL): number {
    let least = Infinity
    for (const { geometry, world } of own) {
      const [, x, , , , y, , , , z, , , , h] = new THREE.Matrix4().multiplyMatrices(by, world).elements as number[]
      const low = ({ min, max }: any) =>
        h! + Math.min(x! * min.x, x! * max.x) + Math.min(y! * min.y, y! * max.y) + Math.min(z! * min.z, z! * max.z)
      if (low(geometry.boundingBox) >= least) continue
      treeOf(geometry).shapecast({
        boundsTraverseOrder: low,
        intersectsBounds: (box: any) => low(box) < least,
        intersectsTriangle: ({ a, b, c }: any) => {
          for (const p of [a, b, c]) least = Math.min(least, h! + x! * p.x + y! * p.y + z! * p.z)
        },
      })
    }
    return least
  }

  let ground = sunk ? Math.min(0, lowest()) : 0
  let stop: Stop<W> = null
  let deadline = Infinity
  let late = false

  /** Whether there is room for what is moved, taken there by a matrix. */
  function free(by: any = STILL): boolean {
    all.copy(whole).applyMatrix4(by).expandByScalar(THIN)
    if (all.min.y < ground && lowest(by) < ground - FINE / 10) {
      stop = 'floor'
      return false
    }
    for (const body of bodies) {
      if (body.through || !all.intersectsBox(body.box)) continue
      const met = meets(by, body)
      if (met) {
        stop = { what: body.what, mesh: met.mesh, top: met.box.max.y }
        return false
      }
    }
    return true
  }

  /** The same for what is put somewhere and came there on no way. */
  const roomy = (by: any) => free(by) && !bodies.some((body) => !body.through && inside(by, body))

  /** How much of a way is open, from 0 to 1. `path` says where what is moved is
   *  at each share of it, and it has room at the beginning. */
  function advance(path: (share: number) => any): number {
    late = false
    stop = null
    const [a, b] = [path(0).clone(), path(1).clone()]
    const far = Math.max(...corners.map((c) => c.clone().applyMatrix4(a).distanceTo(c.clone().applyMatrix4(b))))
    // A turn takes a corner farther than the straight line between its ends.
    const steps = Math.max(1, Math.ceil((far * 1.2) / stride))
    for (let n = 1; n <= steps; n++) {
      if (!free(path(n / steps))) {
        let [open, shut] = [(n - 1) / steps, n / steps]
        const by = stop
        while ((shut - open) * far > FINE) {
          const half = (open + shut) / 2
          if (free(path(half))) open = half
          else shut = half
        }
        stop = by
        return open
      }
      if (performance.now() > deadline && n < steps) {
        late = true
        return n / steps
      }
    }
    return 1
  }

  /** How much higher it has room, up to a limit. Null where it has none. */
  function raise(limit: number, by: any = STILL): number | null {
    const at = (h: number) => new THREE.Matrix4().makeTranslation(0, h, 0).multiply(by)
    const from = Math.max(0, ground - lowest(by))
    if (roomy(at(from))) return from
    const steps = Math.ceil(limit / Math.min(0.02, stride))
    for (let n = 1; n <= steps; n++) {
      if (!roomy(at(from + (limit * n) / steps))) continue
      let [shut, open] = [from + (limit * (n - 1)) / steps, from + (limit * n) / steps]
      while (open - shut > FINE) {
        const half = (open + shut) / 2
        if (roomy(at(half))) open = half
        else shut = half
      }
      return roomy(at(open + SKIN)) ? open + SKIN : open
    }
    return null
  }

  return {
    free, advance, raise, lowest,
    /** What ended the last way, and whether it ended for want of time. */
    stopped: () => stop, late: () => late,
    /** The time by which a way is given up for now. */
    until: (time: number) => { deadline = time },
    /** What lies in something from the beginning comes up out of it where that
     *  takes no more than a step. Else it goes on through it. */
    begin(): number {
      const deep = bodies.filter((body) => lies(STILL, body))
      if (!deep.length) return 0
      const up = raise(FLAT)
      if (up !== null) return up
      deep.forEach((body) => { body.through = true })
      return 0
    },
    /** And is kept out of it once it has left it. */
    left(by: any) {
      for (const body of bodies) if (body.through && !lies(by, body)) body.through = false
      ground = Math.min(0, Math.max(ground, lowest(by)))
    },
  }
}

/** Where a hand has what it holds: the place, the turn and the size of its
 *  handle. */
export interface Hold {
  at: any
  turn: any
  size: any
}
const copyOf = ({ at, turn, size }: Hold): Hold => ({ at: at.clone(), turn: turn.clone(), size: size.clone() })

export type Grip<W> = ReturnType<typeof createGrip<W>>

/** `stands`: turned or sized, it keeps the height of its lowest point. */
export function createGrip<W>(crowd: Crowd<W>, hold: Hold, stands: boolean) {
  const matrix = ({ at, turn, size }: Hold) => new THREE.Matrix4().compose(at, turn, size)
  const from = matrix(hold).invert()
  const by = (h: Hold) => matrix(h).multiply(from)

  const first = copyOf(hold)
  first.at.y += crowd.begin()
  let now = copyOf(first)
  const low = crowd.lowest(by(now))
  const higher = (h: Hold, y: number): Hold => ({ ...h, at: h.at.clone().setY(h.at.y + y) })
  const stood = () => !crowd.free(by(higher(now, -2 * SKIN)))
  const rests = stood()
  /** How much higher it stands than the hand has it. */
  let raised = first.at.y - hold.at.y
  let met: Stop<W> = null

  /** Straight to a place as far as that goes. Whether it got there. */
  function go(to: any): boolean {
    const was = now.at
    const share = crowd.advance((t) => by({ ...now, at: was.clone().lerp(to, t) }))
    now = { ...now, at: was.clone().lerp(to, share) }
    return share === 1
  }

  /** Down onto what is under it, so far at most. Where nothing is there it
   *  stays, and the answer is false. */
  function drop(far: number): boolean {
    const was = now.at.clone()
    if (go(was.clone().setY(was.y - far))) {
      now = { ...now, at: was }
      return false
    }
    now = higher(now, crowd.stopped() === 'floor' ? -crowd.lowest(by(now)) : SKIN)
    return true
  }

  /** Over the edge of what lies flat. */
  function climb(want: any): boolean {
    const edge = crowd.stopped()
    if (!edge || edge === 'floor' || edge.top > crowd.lowest(by(now)) + FLAT) return false
    const was = now.at.clone()
    go(was.clone().setY(was.y + FLAT))
    const to = want.clone().setY(now.at.y)
    const far = now.at.distanceTo(to)
    go(to)
    if (now.at.distanceTo(to) < far - 2 * FINE) return true
    now = { ...now, at: was }
    return false
  }

  /** Past what is in the way, in the plane the hand moves it in. */
  function aside(want: any, across: any): boolean {
    const rest = want.clone().sub(now.at)
    const ways = [20, 40, 60, 80].flatMap((degrees) => [degrees, -degrees]).map((degrees) => {
      const angle = THREE.MathUtils.degToRad(degrees)
      return rest.clone().applyAxisAngle(across, angle).multiplyScalar(Math.cos(angle))
    })
    // Held into the floor it goes along it.
    if (Math.abs(rest.y) > FINE) ways.unshift(rest.clone().setY(0))
    for (const way of ways) {
      const far = way.length()
      if (far < 2 * FINE) continue
      const was = now.at.clone()
      if (!crowd.free(by({ ...now, at: was.clone().addScaledVector(way, Math.min(1, PROBE / far)) }))) continue
      go(was.clone().add(way))
      if (now.at.distanceTo(was) > FINE) return true
    }
    return false
  }

  function slide(goal: any, across: any): boolean {
    const level = rests && Math.abs(goal.y - hold.at.y) < 1e-6
    if (!level) raised = 0
    const want = goal.clone().setY(goal.y + raised)
    const before = want.y
    for (let n = 0; n < 4 && !go(want) && !crowd.late(); n++) {
      met ??= crowd.stopped()
      if (level && climb(want)) want.y = now.at.y
      else if (!across || !aside(want, across)) break
    }
    const late = crowd.late()
    if (level) {
      // On what it stood on it stands still.
      if (now.at.y !== before || !stood()) {
        if (!drop(now.at.y - before + FLAT)) go(now.at.clone().setY(before))
      }
      raised = now.at.y - goal.y
    } else if (met && met !== 'floor' && Math.abs(want.y - now.at.y) > FINE) {
      // It stands on what it was put down on, or hangs under what it was lifted
      // against, and is not a skin deep in it.
      const out = higher(now, want.y < now.at.y ? SKIN : -SKIN)
      if (crowd.free(by(out))) now = out
    }
    return late || crowd.late()
  }

  function turn(goal: Hold): boolean {
    const was = now
    const path = (t: number): Hold => {
      const h = { at: first.at.clone(), turn: was.turn.clone().slerp(goal.turn, t), size: was.size.clone().lerp(goal.size, t) }
      return stands ? higher(h, Math.max(0, low - crowd.lowest(by(h)))) : h
    }
    now = path(crowd.advance((t) => by(path(t))))
    met = crowd.stopped()
    return crowd.late()
  }

  return {
    /** Where what is held gets to when the hand has it there. `across` is at a
     *  right angle to the plane the hand moves it in; without one it goes along
     *  a line. `within`: milliseconds. A way that takes longer ends there, and
     *  is gone on by the next call. */
    follow(goal: Hold, { turns = false, across = null as any, within = Infinity } = {}): Hold {
      crowd.until(performance.now() + within)
      met = null
      this.late = turns ? turn(goal) : slide(goal.at, across)
      crowd.until(Infinity)
      crowd.left(by(now))
      return copyOf(now)
    },
    late: false,
    /** What was in the way. */
    met: (): Met<W> | null => (met && met !== 'floor' ? met : null),
  }
}

