/** The sky of the 3D window and how its picture is developed (lib/scene3dSky.ts). */
import { describe, expect, it } from 'vitest'
import * as THREE from 'three'
import { exposureAt } from '../scene3dSky'

describe('the sky of the 3D window', () => {
  it('sets the picture brighter the lower the sun stands, without a jump', () => {
    const steps = Array.from({ length: 181 }, (_, i) => exposureAt({ height: i / 2 }))
    for (let i = 1; i < steps.length; i++) {
      expect(steps[i]!).toBeLessThanOrEqual(steps[i - 1]! * 1.001)
      expect(steps[i]!).toBeGreaterThan(steps[i - 1]! * 0.6)
    }
    expect(steps.at(-1)).toBeCloseTo(0.0514, 3)
  })

  it('sets it brighter the more clouds there are, without a jump where they begin', () => {
    for (const height of [0, 5, 46, 90]) {
      const steps = Array.from({ length: 101 }, (_, cloud) => exposureAt({ height, cloud }))
      for (let i = 1; i < steps.length; i++) {
        expect(steps[i]! / steps[i - 1]!).toBeGreaterThan(0.97)
        expect(steps[i]! / steps[i - 1]!).toBeLessThan(1.07)
      }
    }
    expect(exposureAt({ height: 46, cloud: 100 })).toBeGreaterThan(exposureAt({ height: 46 }) * 1.2)
  })

  it('has put the look of Blender into the tone mapping of three', () => {
    const code = (THREE.ShaderChunk as Record<string, string>).tonemapping_pars_fragment!
    const own = code.slice(code.indexOf('vec3 CustomToneMapping'))
    expect(own).toContain('color = developed( color )')
    expect(own).not.toContain('agxDefaultContrastApprox')
    expect(code).toContain('vec3 developed( vec3 x )')
    expect(own).toContain('AgXOutsetMatrix * color')
    expect(code.match(/vec3 CustomToneMapping/g)).toHaveLength(1)
  })
})
