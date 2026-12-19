/* eslint-disable @typescript-eslint/no-explicit-any -- three carries no types here */
import { describe, expect, it } from 'vitest'
import * as THREE from 'three'
import { createCrowd, createGrip, type Hold } from '../scene3dBodies'

/* Real meshes: what is tested is how far one gets before it meets another. */
function solid(geometry: any, x = 0, y = 0, z = 0, material = new THREE.MeshBasicMaterial()) {
  const mesh = new THREE.Mesh(geometry, material)
  mesh.position.set(x, y, z)
  return mesh
}
const cube = (side: number, x = 0, y = side / 2, z = 0) => solid(new THREE.BoxGeometry(side, side, side), x, y, z)
const group = (...some: any[]) => new THREE.Group().add(...some)
/** A table of a metre and a half, its top at 75 cm. */
const table = () => group(
  solid(new THREE.BoxGeometry(1.5, 0.05, 1), 0, 0.725, 0),
  ...[-0.7, 0.7].flatMap((x) => [-0.45, 0.45].map((z) => solid(new THREE.BoxGeometry(0.05, 0.7, 0.05), x, 0.35, z))),
)
const holdAt = (x: number, y: number, z: number): Hold =>
  ({ at: new THREE.Vector3(x, y, z), turn: new THREE.Quaternion(), size: new THREE.Vector3(1, 1, 1) })
const UP = new THREE.Vector3(0, 1, 0)

/** A hand that holds something at the foot of it. */
function take(thing: any, others: any[], stands = true) {
  const box = new THREE.Box3().setFromObject(thing)
  const start = holdAt((box.min.x + box.max.x) / 2, box.min.y, (box.min.z + box.max.z) / 2)
  const grip = createGrip(createCrowd([thing], others.map((object, what) => ({ what, object })), { sunk: true }), start, stands)
  return {
    grip, start,
    drag: (x: number, y: number, z: number, across: any = null) =>
      grip.follow({ ...start, at: start.at.clone().add(new THREE.Vector3(x, y, z)) }, { across }).at.sub(start.at).toArray() as number[],
    turn: (axis: [number, number, number], degrees: number) => grip.follow({
      ...start, turn: new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(...axis), THREE.MathUtils.degToRad(degrees)),
    }, { turns: true }),
  }
}
const near = (a: number[], b: number[], digits = 2) => a.forEach((n, i) => expect(n).toBeCloseTo(b[i]!, digits))

describe('solid bodies in the 3D window', () => {
  it('stops at what is in the way, and says what that is', () => {
    const { drag, grip } = take(cube(0.2), [cube(1, 2)])
    near(drag(1, 0, 0), [1, 0, 0], 6)
    expect(grip.met()).toBeNull()
    const [x] = drag(3, 0, 0)
    expect(x).toBeGreaterThan(1.398)
    expect(x).toBeLessThanOrEqual(1.4)
    expect(grip.met()).toMatchObject({ what: 0 })
    near(drag(0.5, 0, 0), [0.5, 0, 0], 6)
  })

  it('does not jump over a thin wall, however far the hand goes at once', () => {
    const wall = solid(new THREE.PlaneGeometry(6, 3).rotateY(Math.PI / 2), 1, 1.5, 0)
    expect(take(cube(0.1), [wall]).drag(50, 0, 0)[0]).toBeCloseTo(0.95, 1)
  })

  it('slides along a wall that stands across, in the plane of the hand alone', () => {
    const wall = solid(new THREE.BoxGeometry(0.1, 3, 20).rotateY(Math.PI / 6), 2, 1.5, 0)
    const along = take(cube(0.2), [wall]).drag(4, 0, 0, UP)
    expect(Math.abs(along[2]!)).toBeGreaterThan(0.5)
    expect(along[1]).toBeCloseTo(0, 6)
    const line = take(cube(0.2), [wall]).drag(4, 0, 0)
    expect(line[2]).toBe(0)
  })

  it('goes under a table and not through its legs', () => {
    const under = take(cube(0.3, -2), [table()])
    near(under.drag(2, 0, 0), [2, 0, 0], 6)
    expect(take(cube(0.3, -2, 0.15, 0.4), [table()]).drag(2, 0, 0)[0]).toBeCloseTo(1.125, 2)
    expect(take(cube(0.8, -2), [table()]).drag(2, 0, 0)[0]).toBeCloseTo(0.85, 2)
  })

  it('comes to stand on what it is put down on, and on the floor', () => {
    const { drag } = take(cube(0.2, 0, 1.6), [table()])
    const [, y] = drag(0, -5, 0)
    expect(1.5 + y!).toBeGreaterThanOrEqual(0.75)
    expect(1.5 + y!).toBeLessThan(0.7515)
    expect(take(cube(0.2, 3, 1.6), [table()]).drag(0, -5, 0)[1]).toBeCloseTo(-1.5, 3)
  })

  it('moves freely on what it stands on, and leaves free what stands on it', () => {
    const cup = cube(0.1, 0, 0.8)
    near(take(cup, [table()]).drag(0.6, 0, 0.2), [0.6, 0, 0.2], 3)
    // The table goes away under the cup, which stays.
    near(take(table(), [cup]).drag(0.3, 0, 0), [0.3, 0, 0], 3)
    // Off the edge it stays at its height: nothing falls.
    expect(take(cup, [table()]).drag(3, 0, 0)[1]).toBeCloseTo(0, 3)
  })

  it('climbs a carpet and comes down from it again', () => {
    const carpet = solid(new THREE.BoxGeometry(2, 0.02, 2), 3, 0.01, 0)
    const { drag } = take(cube(0.4), [carpet])
    const on = drag(3, 0, 0)
    expect(on[0]).toBeCloseTo(3, 6)
    expect(on[1]).toBeGreaterThanOrEqual(0.02)
    expect(on[1]).toBeLessThan(0.0215)
    near(drag(6, 0, 0), [6, 0, 0], 3)
    near(drag(0, 0, 0), [0, 0, 0], 3)
    // Higher than a step it is an obstacle.
    expect(take(cube(0.4), [cube(0.2, 3)]).drag(3, 0, 0)[0]).toBeCloseTo(2.7, 2)
  })

  it('goes under what stands while it lies flat itself, and not through it once it is lifted', () => {
    const carpet = () => solid(new THREE.BoxGeometry(2, 0.02, 1.4), 3, 0.01, 0)
    near(take(carpet(), [table()]).drag(-3, 0, 0), [-3, 0, 0], 3)
    const lifted = carpet()
    lifted.position.x = 0
    expect(0.02 + take(lifted, [table()]).drag(0, 2, 0)[1]!).toBeLessThan(0.71)
    // A small thing is not flat for being low.
    expect(take(cube(0.04, 3), [cube(1)]).drag(-3, 0, 0)[0]).toBeCloseTo(-2.48, 2)
  })

  it('tipped over it rests on the floor, and it stops turning where it meets something', () => {
    const tower = solid(new THREE.BoxGeometry(0.2, 1, 0.2), 0, 0.5, 0)
    const free = take(tower, [])
    const { at } = free.turn([0, 0, 1], 90)
    expect(at.y).toBeCloseTo(0.1, 2)
    const blocked = take(tower, [solid(new THREE.BoxGeometry(0.1, 3, 3), -0.5, 1.5, 0)]).turn([0, 0, 1], 90)
    const angle = THREE.MathUtils.radToDeg(2 * Math.acos(blocked.turn.w))
    expect(angle).toBeGreaterThan(15)
    expect(angle).toBeLessThan(60)
  })

  it('what is in another thing already can be pulled out, and not be pushed in again', () => {
    const { drag } = take(cube(0.4, 0.5), [cube(1)])
    near(drag(0.1, 0, 0), [0.1, 0, 0], 6)
    near(drag(1, 0, 0), [1, 0, 0], 6)
    expect(drag(0, 0, 0)[0]).toBeCloseTo(0.2, 2)
  })

  it('knows what lies in another as a whole, and what stands in a room', () => {
    const crowd = (thing: any, other: any) => createCrowd([thing], [{ what: 0, object: other }])
    const mouse = () => cube(0.1, 0, 0.5)
    expect(crowd(mouse(), cube(1)).raise(0)).toBeNull()
    expect(crowd(cube(1), mouse()).raise(0)).toBeNull()
    // Standing on the same floor, asked twice.
    const low = crowd(cube(0.2, 0.1), cube(1, 0.1))
    for (let n = 0; n < 2; n++) expect(low.raise(0.05)).toBeNull()
    expect(low.raise(3)).toBeCloseTo(1, 2)
    const wall = (x: number, w: number, d: number, z = 0) => solid(new THREE.BoxGeometry(w, 2.5, d), x, 1.25, z)
    const room = group(wall(-2, 0.1, 4), wall(2, 0.1, 4), wall(0, 4, 0.1, -2), wall(0, 4, 0.1, 2))
    expect(crowd(mouse(), room).raise(0)).toBe(0)
    // Out of it by hand, and not in again.
    const { drag } = take(mouse(), [cube(1)])
    near(drag(2, 0, 0), [2, 0, 0], 6)
    expect(drag(0, 0, 0)[0]).toBeCloseTo(0.55, 2)
  })

  it('lies a picture on a table, and lets it not through', () => {
    const sheet = solid(new THREE.PlaneGeometry(0.4, 0.3).rotateX(-Math.PI / 2), 0, 1.5, 0)
    const y = 1.5 + take(sheet, [table()]).drag(0, -1.4, 0)[1]!
    expect(y).toBeGreaterThanOrEqual(0.75)
    expect(y).toBeLessThan(0.756)
  })

  it('lets leaves give way and a trunk not', () => {
    const leaf = new THREE.MeshBasicMaterial({ transparent: true })
    const tree = group(
      solid(new THREE.CylinderGeometry(0.1, 0.1, 3), 2, 1.5, 0), solid(new THREE.SphereGeometry(1.2), 2, 1, 0, leaf))
    expect(take(cube(0.2), [tree]).drag(4, 0, 0)[0]).toBeCloseTo(1, 1)
    tree.userData.leafy = true
    expect(take(cube(0.2), [tree]).drag(4, 0, 0)[0]).toBeCloseTo(1.8, 1)
    // A fern is nothing but leaves.
    const fern = group(solid(new THREE.SphereGeometry(0.5), 2, 0.5, 0, leaf))
    fern.userData.leafy = true
    expect(take(cube(0.2), [fern]).drag(4, 0, 0)[0]).toBeLessThan(1.6)
  })

  it('says how much higher there is room', () => {
    const crowd = (y: number, sunk = false) => createCrowd([cube(0.2, 0, y)], [{ what: 0, object: table() }], { sunk })
    const on = 0.65 + crowd(0.75).raise(1)!
    expect(on).toBeGreaterThanOrEqual(0.75)
    expect(on).toBeLessThan(0.753)
    expect(crowd(0.75).raise(0.02)).toBeNull()
    // Below the floor it comes up to it, whatever the limit.
    expect(crowd(-0.4).raise(0)).toBeCloseTo(0.5, 3)
  })
})
