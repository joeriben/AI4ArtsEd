/* eslint-disable @typescript-eslint/no-explicit-any -- three carries no types here */
import { describe, expect, it } from 'vitest'
import { Box3, Vector3 } from 'three'
import { createSurfaces, type Solid } from '../scene3dSolids'

const look = { color: '#884422' }
function partOf(...solids: Solid[]) {
  return createSurfaces().partOf({ look, solids })
}
function boxOf(part: any) {
  const box = new Box3().setFromObject(part, true)
  return [...box.min.toArray(), ...box.max.toArray()] as number[]
}
const near = (wanted: number[]) => wanted.map((n) => expect.closeTo(n, 2))

/** The share of the faces whose own side is the one their light comes from. */
function outward(part: any): number {
  let right = 0, all = 0
  for (const mesh of part.children) {
    const { position, normal } = mesh.geometry.attributes
    for (let i = 0; i < position.count; i += 3) {
      const [a, b, c] = [0, 1, 2].map((k) => new Vector3().fromBufferAttribute(position, i + k)) as [any, any, any]
      const face = b.clone().sub(a).cross(c.clone().sub(a))
      if (face.length() < 1e-12) continue
      all++
      if (face.dot(new Vector3().fromBufferAttribute(normal, i)) > 0) right++
    }
  }
  return right / all
}

const SOLIDS: [string, Solid, number[]][] = [
  ['box', { solid: 'box', size: [1, 2, 0.5], round: 0.05 }, [-0.5, -1, -0.25, 0.5, 1, 0.25]],
  ['cylinder', { solid: 'cylinder', radius: [0.2, 0.1], height: 1 }, [-0.2, -0.5, -0.2, 0.2, 0.5, 0.2]],
  ['ball', { solid: 'ball', size: [1, 0.5, 1] }, [-0.5, -0.25, -0.5, 0.5, 0.25, 0.5]],
  ['ring', { solid: 'ring', radius: 0.5, rod: 0.02 }, [-0.52, -0.52, -0.02, 0.52, 0.52, 0.02]],
  ['turned', { solid: 'turned', profile: [[0.1, 0], [0.2, 0.3], [0, 1]] }, [-0.2, 0, -0.2, 0.2, 1, 0.2]],
  ['cut', { solid: 'cut', outline: [[0, 0], [1, 0], [1, 0.5], [0, 0.5]], holes: [[[0.2, 0.1], [0.4, 0.1], [0.4, 0.3]]], depth: 0.1, round: 0.01 }, [0, 0, -0.05, 1, 0.5, 0.05]],
  ['bent', { solid: 'bent', path: [[0, 0, 0], [0, 1, 0]], radius: [0.1, 0.05] }, [-0.1, -0.1, -0.1, 0.1, 1.05, 0.1]],
]

describe('the solids of a built object', () => {
  it.each(SOLIDS)('%s: has the measures it was given, and its faces look outward', (_name, solid, wanted) => {
    const part = partOf(solid)
    expect(boxOf(part)).toEqual(near(wanted))
    expect(outward(part)).toBeGreaterThan(0.99)
    expect(outward(partOf({ ...solid, at: [1, 0, 0], mirror: 'x' }))).toBeGreaterThan(0.99)
  })

  it('turns first about x, then y, then z', () => {
    // A rod along z, tipped upright about x: the turn about y leaves it there.
    expect(boxOf(partOf({ solid: 'box', size: [0.1, 0.1, 1], turn: [90, 45, 0] })).slice(1, 2)).toEqual(near([-0.5]))
  })

  it('repeats in rows, around an axis, and on the other side', () => {
    const leg: Solid = { solid: 'box', size: [0.1, 0.1, 0.1], at: [0.5, 0, 0.4] }
    expect(boxOf(partOf({ ...leg, mirror: 'xz' }))).toEqual(near([-0.55, -0.05, -0.45, 0.55, 0.05, 0.45]))
    expect(boxOf(partOf({ ...leg, copies: [{ count: 3, by: [1, 0, 0] }, { count: 2, by: [0, 1, 0] }] }))).toEqual(near([0.45, -0.05, 0.35, 2.55, 1.05, 0.45]))
    expect(boxOf(partOf({ solid: 'ball', size: [0.2, 0.2, 0.2], at: [1, 0, 0], copies: [{ count: 4, about: [0, 0], degrees: 90 }] }))).toEqual(near([-1.1, -0.1, -1.1, 1.1, 0.1, 1.1]))
  })

  it('makes one mesh for each look of a part', () => {
    const part = partOf({ solid: 'ball', size: [1, 1, 1] }, { solid: 'ball', size: [1, 1, 1] },
      { solid: 'ball', size: [1, 1, 1], look: { color: '#ffffff', grain: 'wood' } })
    expect(part.children).toHaveLength(2)
    expect(part.children[1].material.map).toBeTruthy()
  })
})
