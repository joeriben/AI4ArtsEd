import { describe, expect, it } from 'vitest'
import { ref } from 'vue'
import { mediumFromZone, resolveRoute, settleMedium } from '../useMaterialRouting'
import { useMediumInference } from '../useMediumInference'

/**
 * The medium the elements in the Aktivkreis settle before the written words
 * are read (since 2026-11-22). The configs in the shape the configs route sends
 * them; devserver/tests/test_flow_zone_medium_configs.py holds the real configs
 * to the two fields read here.
 */
const photography = { properties: ['technical_imaging'], media_preferences: { default_output: 'image' } }
const poetry = { properties: ['poetry'], media_preferences: { default_output: 'image' } }
const p5js = { properties: ['aesthetics'], media_preferences: { default_output: 'code' } }

describe('the medium the Aktivkreis settles', () => {
  it('settles nothing when nothing in the circle carries a medium', () => {
    expect(mediumFromZone([], false)).toBeNull()
    expect(mediumFromZone([poetry], false)).toBeNull()
    // The list of configs has not arrived yet.
    expect(mediumFromZone([undefined], false)).toBeNull()
  })

  it('makes a picture of a photography perspective, and of a LoRA', () => {
    expect(mediumFromZone([photography], false)).toBe('image')
    expect(mediumFromZone([], true)).toBe('image')
    expect(mediumFromZone([poetry], true)).toBe('image')
  })

  it('makes code of a p5.js perspective, even beside a LoRA', () => {
    expect(mediumFromZone([p5js], false)).toBe('code')
    expect(mediumFromZone([p5js], true)).toBe('code')
  })

  it('makes a video of a video and a sound laid together, before everything else in the circle', () => {
    expect(mediumFromZone([], false, true)).toBe('video')
    expect(mediumFromZone([photography], true, true)).toBe('video')
    expect(mediumFromZone([p5js], false, true)).toBe('video')
  })

  it('follows the last perspective in the chain that carries a medium', () => {
    expect(mediumFromZone([photography, p5js], false)).toBe('code')
    expect(mediumFromZone([p5js, photography], false)).toBe('image')
    expect(mediumFromZone([p5js, poetry], false)).toBe('code')
  })
})

describe('the order the medium is settled in', () => {
  const written = 'video' as const
  it('puts a pick by hand before everything', () => {
    expect(settleMedium({ manual: 'sound', song: true, zone: 'image', written })).toBe('sound')
    expect(settleMedium({ manual: '3d', song: false, zone: 'image', written })).toBe('3d')
  })

  it('keeps a song of two texts before the circle', () => {
    expect(settleMedium({ manual: null, song: true, zone: 'image', written })).toBe('sound')
    expect(settleMedium({ manual: null, song: true, zone: 'code', written })).toBe('sound')
  })

  it('puts the circle before the written words', () => {
    expect(settleMedium({ manual: null, song: false, zone: 'image', written })).toBe('image')
    expect(settleMedium({ manual: null, song: false, zone: null, written })).toBe('video')
  })

  it('keeps a film scene a picture with a LoRA and a photography perspective', () => {
    const text = ref('A scene from a film: two riders cross a river at dawn.')
    const { primary } = useMediumInference(text)
    expect(primary.value).toBe('video')
    expect(
      settleMedium({
        manual: null,
        song: false,
        zone: mediumFromZone([photography], true),
        written: primary.value,
      })
    ).toBe('image')
  })
})

describe('a medium the circle settles, against pictures on the board', () => {
  it('holds code against two pictures, which are read into words', () => {
    expect(
      resolveRoute({ imageCount: 2, medium: 'code', t2xConfigId: 'p5js_code', mediumPinned: true })
    ).toEqual({ outputConfigId: 'p5js_code', medium: 'code', maxImages: 0, imageParam: 'none' })
  })
})
