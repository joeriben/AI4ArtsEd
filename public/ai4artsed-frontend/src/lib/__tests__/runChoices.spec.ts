import { describe, expect, it } from 'vitest'
import { kindOf, rowsOf, sentOf, type RunChoices } from '../runChoices'

const PICTURE: RunChoices = {
  ratio: { steps: ['16:9', '1:1', '9:16'], default: '1:1' },
  size: { steps: ['1k', '1.5k', '2k'], default: '1k' },
}
const VIDEO: RunChoices = {
  ratio: { steps: ['16:9', '9:16'], default: '16:9' },
  size: { steps: ['480p', '720p'], default: '480p' },
  seconds: { steps: [5, 10], default: 10 },
}
const SOUND: RunChoices = { seconds: { steps: [10, 20, 30], default: null } }
const limits = (over = {}) => ({ image: '2k', video: '480p', seconds: false, ...over }) as const

describe('what the model chip offers', () => {
  it('tells a picture, a video and a sound apart', () => {
    expect([PICTURE, VIDEO, SOUND].map(kindOf)).toEqual(['image', 'video', 'sound'])
  })

  it('goes up to the course leader\'s limit, and to the default one without a leader', () => {
    const sizes = (over?: object) => rowsOf(PICTURE, {}, over ? limits(over) : null).find((r) => r.name === 'size')?.steps
    expect(sizes()).toEqual(['1k', '1.5k', '2k'])
    expect(sizes({ image: '1.5k' })).toEqual(['1k', '1.5k'])
    expect(sizes({ image: '1k' })).toBeUndefined()
    expect(rowsOf(VIDEO, {}, limits()).map((r) => r.name)).toEqual(['ratio'])
    expect(rowsOf(VIDEO, {}, limits({ video: '720p', seconds: true })).map((r) => r.name)).toEqual(['ratio', 'size', 'seconds'])
  })

  it('names no length where the leader has not allowed it', () => {
    expect(rowsOf(SOUND, { seconds: 20 }, limits())).toEqual([])
  })

  it('offers a length only at the sizes the model can do it at', () => {
    const video: RunChoices = { ...VIDEO, seconds: { steps: [5, 10, 20], default: 10, up_to: { '720p': 10 } } }
    const all = limits({ video: '720p', seconds: true })
    const seconds = (size: string) => rowsOf(video, { size, seconds: 20 }, all).find((r) => r.name === 'seconds')
    expect(seconds('480p')).toMatchObject({ steps: [5, 10, 20], value: 20 })
    expect(seconds('720p')).toMatchObject({ steps: [5, 10], value: 10 })
  })

  it('puts the case without a value of its own first', () => {
    expect(rowsOf(SOUND, {}, limits({ seconds: true }))[0]).toMatchObject({ steps: [null, 10, 20, 30], value: null })
  })

  it('sends what differs from the model\'s own, and nothing the model does not offer', () => {
    expect(sentOf(rowsOf(PICTURE, {}, limits()))).toEqual({})
    expect(sentOf(rowsOf(PICTURE, { ratio: '16:9', size: '1k' }, limits()))).toEqual({ aspect_ratio: '16:9' })
    expect(sentOf(rowsOf(PICTURE, { ratio: '21:9', size: '2k' }, limits({ image: '1.5k' })))).toEqual({})
    expect(sentOf(rowsOf(SOUND, { seconds: 20 }, limits({ seconds: true })))).toEqual({ seconds: 20 })
    expect(sentOf(rowsOf(null, { ratio: '16:9' }, limits()))).toEqual({})
  })
})
