import { computed, onMounted, onUnmounted, ref, type ComputedRef, type Ref } from 'vue'

/**
 * A window that lies OVER the page: moved by its title bar, resized at every
 * edge and corner, its place and size kept on this machine.
 *
 * It never takes room from the page. Whatever a window shows, the page under
 * it keeps its layout; a window that is in the way is moved or made smaller by
 * the person who opened it.
 *
 * Pointer events throughout, so a finger on a tablet does what a mouse does.
 * The handles need `touch-action: none` in the stylesheet, or the browser
 * takes the gesture for scrolling.
 */
export interface WindowBox {
  left: number
  top: number
  width: number
  height: number
}

/** The edges a handle moves: one letter for an edge, two for a corner. */
export type WindowEdge = 'n' | 's' | 'e' | 'w' | 'ne' | 'nw' | 'se' | 'sw'
export const WINDOW_EDGES: readonly WindowEdge[] = ['n', 's', 'e', 'w', 'ne', 'nw', 'se', 'sw']

interface Options {
  /** localStorage key of place and size. */
  storageKey: string
  minWidth: number
  minHeight: number
  /** Distance kept to the edges of the browser window. */
  margin: number
  /** The line no window rises above, in viewport pixels: the platform's header
   *  stays free, because the button that closes the window stands in it. */
  ceiling: Ref<number>
  /** Place and size where nobody has moved or resized it yet. */
  initial: (view: { width: number; height: number }) => WindowBox
}

export interface FloatingWindow {
  box: ComputedRef<WindowBox>
  startMove: (event: PointerEvent) => void
  startResize: (edge: WindowEdge, event: PointerEvent) => void
  reset: () => void
}

const between = (low: number, value: number, high: number): number =>
  Math.max(low, Math.min(Math.max(low, high), value))

export function useFloatingWindow(options: Options): FloatingWindow {
  const { storageKey, minWidth, minHeight, margin, ceiling } = options
  const view = ref({ width: window.innerWidth, height: window.innerHeight })
  const chosen = ref<WindowBox | null>(read())

  function read(): WindowBox | null {
    try {
      const raw = JSON.parse(localStorage.getItem(storageKey) ?? 'null') as Partial<WindowBox> | null
      if (!raw) return null
      const { left, top, width, height } = raw
      return [left, top, width, height].every((n) => Number.isFinite(n))
        ? { left: left!, top: top!, width: width!, height: height! }
        : null
    } catch {
      return null
    }
  }

  function keep(): void {
    try {
      if (chosen.value) localStorage.setItem(storageKey, JSON.stringify(chosen.value))
      else localStorage.removeItem(storageKey)
    } catch {
      // Storage refused the write: place and size hold for this visit.
    }
  }

  /** The box as it stands: whole inside the browser window, whatever its size.
   *  What a person chose is kept as chosen, so a tablet turned on its side and
   *  back shows the window where it was. */
  function inside(b: WindowBox): WindowBox {
    const top0 = ceiling.value
    const width = between(Math.min(minWidth, view.value.width - 2 * margin), b.width, view.value.width - 2 * margin)
    const roomDown = view.value.height - margin - top0
    const height = between(Math.min(minHeight, roomDown), b.height, roomDown)
    return {
      width,
      height,
      left: between(margin, b.left, view.value.width - margin - width),
      top: between(top0, b.top, view.value.height - margin - height),
    }
  }

  const box = computed(() => inside(chosen.value ?? options.initial(view.value)))

  /** One gesture on one handle, from the press to the release. */
  function follow(event: PointerEvent, step: (dx: number, dy: number, from: WindowBox) => WindowBox): void {
    if (event.button !== 0) return
    const handle = event.currentTarget as HTMLElement
    const from = { ...box.value }
    const { clientX, clientY, pointerId } = event
    let moved = false

    const onMove = (e: PointerEvent): void => {
      if (e.pointerId !== pointerId) return
      const dx = e.clientX - clientX
      const dy = e.clientY - clientY
      // A press that trembles is a press.
      if (!moved && Math.abs(dx) < 4 && Math.abs(dy) < 4) return
      moved = true
      chosen.value = inside(step(dx, dy, from))
    }
    const onEnd = (e: PointerEvent): void => {
      if (e.pointerId !== pointerId) return
      handle.removeEventListener('pointermove', onMove)
      handle.removeEventListener('pointerup', onEnd)
      handle.removeEventListener('pointercancel', onEnd)
      if (moved) keep()
    }
    handle.setPointerCapture?.(pointerId)
    handle.addEventListener('pointermove', onMove)
    handle.addEventListener('pointerup', onEnd)
    handle.addEventListener('pointercancel', onEnd)
    event.preventDefault()
  }

  /** A press on a control in the title bar belongs to that control. */
  function startMove(event: PointerEvent): void {
    if ((event.target as HTMLElement).closest('button, a')) return
    follow(event, (dx, dy, from) => ({ ...from, left: from.left + dx, top: from.top + dy }))
  }

  /** The opposite edge stands still: only the edge under the hand moves. */
  function startResize(edge: WindowEdge, event: PointerEvent): void {
    follow(event, (dx, dy, from) => {
      const right = from.left + from.width
      const bottom = from.top + from.height
      const next = { ...from }
      if (edge.includes('e')) next.width = between(minWidth, from.width + dx, view.value.width - margin - from.left)
      if (edge.includes('s')) next.height = between(minHeight, from.height + dy, view.value.height - margin - from.top)
      if (edge.includes('w')) {
        next.left = between(margin, from.left + dx, right - minWidth)
        next.width = right - next.left
      }
      if (edge.includes('n')) {
        next.top = between(ceiling.value, from.top + dy, bottom - minHeight)
        next.height = bottom - next.top
      }
      return next
    })
  }

  function reset(): void {
    chosen.value = null
    keep()
  }

  const onViewChange = (): void => {
    view.value = { width: window.innerWidth, height: window.innerHeight }
  }
  onMounted(() => window.addEventListener('resize', onViewChange))
  onUnmounted(() => window.removeEventListener('resize', onViewChange))

  return { box, startMove, startResize, reset }
}
