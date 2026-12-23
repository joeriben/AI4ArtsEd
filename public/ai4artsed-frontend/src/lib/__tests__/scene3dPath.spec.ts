import { describe, expect, it } from 'vitest'
import { along, picturesOf, type Stop } from '../scene3dPath'

/* The way of the camera: through the views it was given, at the moments that
   fall to them, without overshooting one. */
const stop = (x: number, lens = 40, target = [0, 0, 0]): Stop => ({ at: [x, 1, 5], target, lens })
const near = (a: number[], b: number[]) => a.forEach((n, i) => expect(n).toBeCloseTo(b[i]!, 6))

describe('the travel of the camera', () => {
  it('goes through each view at the moment that falls to it, and rests at the ends', () => {
    const stops = [stop(0), stop(2, 80), stop(3, 20)]
    const shot = along({ stops, seconds: 10 })
    // With the slow start and end, a view between is passed where the eased
    // share of the time reaches its place.
    const when = (u: number) => (Math.acos(1 - 2 * u) / Math.PI) * 10
    stops.forEach((one, i) => {
      const { at, lens } = shot(when(i / (stops.length - 1)))
      near(at, one.at)
      expect(lens).toBeCloseTo(one.lens, 6)
    })
    near(shot(-1).at, stops[0]!.at)
    near(shot(99).at, stops[2]!.at)
    // It sets out slowly: in the first tenth it covers far less than a tenth.
    expect(shot(1).at[0]).toBeLessThan(0.1 * 2)
  })

  it('stays between views where they lie close together, and in place where they share it', () => {
    const shot = along({ stops: [stop(0), stop(0, 40, [2, 0, 0]), stop(10)], seconds: 8 })
    for (let t = 0; t <= 8; t += 0.05) {
      const { at, lens } = shot(t)
      expect(at[0]).toBeGreaterThanOrEqual(-1e-9)
      expect(at[0]).toBeLessThanOrEqual(10 + 1e-9)
      expect(lens).toBeCloseTo(40, 9)
    }
    // While it turns from the first view to the second it does not move.
    const when = (Math.acos(0) / Math.PI) * 8
    for (let t = 0; t <= when; t += 0.05) expect(shot(t).at[0]).toBeCloseTo(0, 9)
  })

  it('counts the focal length in its logarithm, and one view stays where it is', () => {
    const shot = along({ stops: [stop(0, 20), stop(0, 80)], seconds: 4 })
    expect(shot(2).lens).toBeCloseTo(40, 6)
    const still = along({ stops: [stop(4, 50)], seconds: 4 })
    near(still(3).at, [4, 1, 5])
    expect(still(3).lens).toBe(50)
    expect(() => along({ stops: [], seconds: 4 })).toThrow()
  })

  it('has a picture for the first and for the last view', () => {
    expect(picturesOf(8, 30)).toBe(241)
    expect(picturesOf(2, 60)).toBe(121)
  })
})
