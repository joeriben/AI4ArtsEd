/** The floor of the 3D window (lib/scene3dGround.ts). */
import { describe, expect, it } from 'vitest'
import { even } from '../scene3dGround'

const SIDE = 64

describe('a picture that is laid beside itself', () => {
  it('loses the stretches that are lighter than the rest, and keeps what is small', () => {
    const points = new Uint8ClampedArray(SIDE * SIDE * 4)
    for (let y = 0; y < SIDE; y++) for (let x = 0; x < SIDE; x++) {
      const stretch = 120 + 60 * Math.sin((2 * Math.PI * x) / SIDE)
      const small = (x + y) % 2 ? 12 : -12
      points.set([stretch + small, stretch + small, stretch + small, 255], 4 * (y * SIDE + x))
    }
    const column = (x: number) => Array.from({ length: SIDE }, (_, y) => points[4 * (y * SIDE + x)]!)
    const mean = (of: number[]) => of.reduce((a, b) => a + b) / of.length
    expect(mean(column(16)) - mean(column(48))).toBeGreaterThan(100)
    even(points, SIDE)
    expect(Math.abs(mean(column(16)) - mean(column(48)))).toBeLessThan(6)
    expect(Math.max(...column(16)) - Math.min(...column(16))).toBeGreaterThan(12)
    expect(points[3]).toBe(255)
  })
})
