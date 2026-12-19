import { describe, it, expect } from 'vitest'
import { GAP, placeBeside, roomFor, roomOn, type Footprint, type Viewer } from '../scene3dSpace'

const viewer: Viewer = { right: [1, 0], toward: [0, 1] }
const chair: Footprint = { x: 0, z: 0, w: 0.6, d: 0.6 }
const ladder = { w: 1, d: 0.5 }

describe('places on the floor of the 3D window', () => {
  it('puts a thing on the side the person sees', () => {
    expect(placeBeside(chair, ladder, 'right', viewer, []).x).toBeCloseTo(0.3 + 0.5 + GAP)
    expect(placeBeside(chair, ladder, 'left', viewer, []).x).toBeCloseTo(-0.9)
    expect(placeBeside(chair, ladder, 'front', viewer, []).z).toBeCloseTo(0.3 + 0.25 + GAP)
    expect(placeBeside(chair, ladder, 'behind', viewer, []).z).toBeCloseTo(-0.65)
    const turned: Viewer = { right: [0, -1], toward: [1, 0] }
    expect(placeBeside(chair, ladder, 'front', turned, []).x).toBeCloseTo(0.9)
  })

  it('goes further out where something stands already', () => {
    const can: Footprint = { x: 0.9, z: 0, w: 0.4, d: 0.4 }
    const { x } = placeBeside(chair, ladder, 'right', viewer, [can])
    expect(x - 0.5).toBeGreaterThanOrEqual(1.1)
    // The stage hands in where the thing stands now along with its size.
    const here = { ...ladder, x: 4, z: 4 }
    expect(placeBeside(chair, here, 'right', viewer, [can]).x).toBeCloseTo(x)
  })

  it('stays clear of the others where the direction asked for is full', () => {
    const wall: Footprint = { x: 5, z: 0, w: 9, d: 0.2 }
    const place = { ...ladder, ...placeBeside(chair, ladder, 'right', viewer, [wall]) }
    expect(Math.abs(place.z) >= 0.35 || place.x + 0.5 <= 0.5).toBe(true)
    expect(Math.abs(place.x) >= 0.8 || Math.abs(place.z) >= 0.55).toBe(true)
  })

  it('stands a second thing on top of another next to the first', () => {
    const top: Footprint = { x: 2, z: 1, w: 1.1, d: 0.5 }
    const can = { w: 0.2, d: 0.4 }
    const anywhere = () => true
    expect(roomOn(top, can, [], anywhere)).toEqual({ x: 2, z: 1 })
    const second = roomOn(top, can, [{ x: 2, z: 1, ...can }], anywhere)
    expect(Math.abs(second.x - 2)).toBeGreaterThanOrEqual(0.2 - 1e-9)
    expect(Math.abs(second.x - 2)).toBeLessThan(0.3)
    // Nowhere else is as high as the middle, or the top is too small for two.
    expect(roomOn(top, can, [{ x: 2, z: 1, ...can }], () => false)).toEqual({ x: 2, z: 1 })
    expect(roomOn({ x: 0, z: 0, ...can }, { w: 1, d: 1 }, [], anywhere)).toEqual({ x: 0, z: 0 })
  })

  it('finds room next to what stands in the middle', () => {
    const { x, z } = roomFor(ladder, [chair], { x: 0, z: 0 })
    expect(Math.abs(x) >= 0.8 - 1e-6 || Math.abs(z) >= 0.55 - 1e-6).toBe(true)
    expect(Math.hypot(x, z)).toBeLessThan(1.2)
    expect(roomFor(ladder, [], { x: 0.2, z: 0.1 })).toEqual({ x: expect.closeTo(0.2), z: expect.closeTo(0.1) })
  })
})
