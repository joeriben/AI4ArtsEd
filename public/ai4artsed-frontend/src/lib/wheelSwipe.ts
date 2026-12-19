/**
 * A swipe of two fingers on a trackpad and the wheel of a mouse arrive as the
 * same event (2026-12-19). In a view of a 3D scene they do different things: the
 * swipe shifts it, as on every table of the platform (composables/usePanZoom.ts),
 * the wheel zooms. A pinch arrives as a swipe with Ctrl and zooms; so does a
 * swipe with Ctrl or Cmd held.
 */

/** A wheel turns by notches, in whole lines or with 120 to a notch, and never to
 *  the side. macOS speeds it up in 65536ths of a line of forty pixels: 4.000244
 *  for a slow notch. */
function notched(e: WheelEvent): boolean {
  if (e.deltaMode !== 0) return true
  if (e.deltaX || !e.deltaY) return false
  const { wheelDeltaY = 0 } = e as WheelEvent & { wheelDeltaY?: number }
  if (wheelDeltaY && wheelDeltaY % 120 === 0) return true
  const share = (e.deltaY * 65536) / 40
  return !Number.isInteger(e.deltaY) && Math.abs(share - Math.round(share)) < 0.01
}

/** What a row of them began as it stays, unless it goes to the side: a fast swipe
 *  can hit a whole notch. In milliseconds. */
const ROW = 200

/** Whether an event of one view is a swipe that shifts it. */
export function createSwipe(): (e: WheelEvent) => boolean {
  let swiping = false
  let last = -Infinity
  return (e) => {
    if (e.timeStamp - last > ROW) swiping = !notched(e)
    else if (e.deltaX) swiping = true
    last = e.timeStamp
    return swiping && !e.ctrlKey && !e.metaKey
  }
}
