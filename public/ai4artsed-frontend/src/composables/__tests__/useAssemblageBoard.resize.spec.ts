import { afterEach, describe, expect, it } from 'vitest'
import { AUDIO_CARD_H, useAssemblageBoard } from '../useAssemblageBoard'

// The engine reads only the pointer's position, and listens on `window`.
const press = (x: number, y: number) =>
  new MouseEvent('pointerdown', { clientX: x, clientY: y }) as unknown as PointerEvent
const move = (x: number, y: number) =>
  window.dispatchEvent(new MouseEvent('pointermove', { clientX: x, clientY: y }))
const release = () => window.dispatchEvent(new MouseEvent('pointerup'))

afterEach(release)

describe('pulling the corner of a card on the flow board', () => {
  it('lets a sound card grow taller as well as wider', () => {
    const board = useAssemblageBoard()
    const sound = board.addMedia('audio', '/a.wav', 'run-1')
    expect(sound.h).toBe(AUDIO_CARD_H)
    const w0 = sound.w

    board.startItemResize(press(100, 100), sound)
    move(140, 220)
    release()

    expect(sound.h).toBe(AUDIO_CARD_H + 120)
    expect(sound.w).toBe(w0 + 40)
  })

  it('is born at three times the height it had when it was only its player and the bar', () => {
    const board = useAssemblageBoard()
    const sound = board.addMedia('audio', '/a.wav', 'run-1')

    // 18 px bar + 56 px player made 74 px; the card carries the same bar.
    expect(sound.h + 18).toBeGreaterThanOrEqual(3 * 74)
  })

  it('never takes a sound card below the height it is born with', () => {
    const board = useAssemblageBoard()
    const sound = board.addMedia('audio', '/a.wav', 'run-1')

    board.startItemResize(press(100, 300), sound)
    move(100, 100)
    release()

    expect(sound.h).toBe(AUDIO_CARD_H)
  })

  it('takes a stretched sound card back to the height it is born with, and no further', () => {
    const board = useAssemblageBoard()
    const sound = board.addMedia('audio', '/a.wav', 'run-1')

    board.startItemResize(press(0, 0), sound)
    move(0, 200)
    release()
    expect(sound.h).toBe(AUDIO_CARD_H + 200)

    board.startItemResize(press(0, 200), sound)
    move(0, -400)
    release()
    expect(sound.h).toBe(AUDIO_CARD_H)
  })

  it('keeps the aspect ratio of a picture, whose height the picture draws', () => {
    const board = useAssemblageBoard()
    const picture = board.addImage('/p.png')
    const ratio = picture.h / picture.w

    board.startItemResize(press(0, 0), picture)
    move(100, 0)
    release()

    expect(picture.w).toBe(290)
    expect(picture.h).toBe(Math.round(ratio * 290))
  })
})
