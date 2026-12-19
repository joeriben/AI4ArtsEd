import { describe, expect, it } from 'vitest'
import { createSwipe } from '../wheelSwipe'

describe('a swipe or a wheel', () => {
  /** What each event of a row is taken for. `at`: when it comes, in milliseconds. */
  const read = (...row: { at: number; deltaY?: number; deltaX?: number }[]) => {
    const swipes = createSwipe()
    return row.map(({ at, deltaY = 0, deltaX = 0 }) =>
      swipes({ timeStamp: at, deltaMode: 0, deltaX, deltaY, wheelDeltaY: -3 * deltaY } as unknown as WheelEvent))
  }

  it('stays what it began as while it goes on', () => {
    expect(read({ at: 0, deltaY: 7 }, { at: 16, deltaY: 40 }, { at: 32, deltaY: 80 })).toEqual([true, true, true])
    expect(read({ at: 0, deltaY: 40 }, { at: 16, deltaY: 44 }, { at: 900, deltaY: 44 })).toEqual([false, false, true])
  })

  it('is a swipe from where it goes to the side', () => {
    expect(read({ at: 0, deltaY: 40 }, { at: 16, deltaY: 30, deltaX: 1 }, { at: 32, deltaY: 40 })).toEqual([false, true, true])
  })
})
