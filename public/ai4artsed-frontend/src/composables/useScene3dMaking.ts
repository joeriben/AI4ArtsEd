/**
 * The objects of the build list that are on their way into the scene
 * (components/Scene3dEditor.vue, 2026-12-19). A file of the library is there in
 * a second, what the language model builds takes minutes: none waits for
 * another kind, and each comes in when it is ready. What does not come about
 * holds up nothing else.
 */
import { onBeforeUnmount, ref } from 'vue'
import { isAbortError } from '@/services/directRun'

/** How many come about at a time: files of a library, objects the language
 *  model builds, each a question of its own, and what the graphics card makes. */
const AT_ONCE = { library: 4, built: 3, generated: 1 }
export type Lane = keyof typeof AT_ONCE

export function useScene3dMaking<T extends { id: number }>(does: {
  laneOf: (one: T) => Lane
  make: (one: T, signal: AbortSignal) => Promise<void>
  failed: (one: T, cause: unknown) => void
}) {
  /** All that are on their way, with those whose turn comes later. */
  const making = ref<number[]>([])
  /** Those that were stopped and have not ended yet. */
  const stopping = ref<number[]>([])
  const waiting: Record<Lane, T[]> = { library: [], built: [], generated: [] }
  const out = new Map<number, AbortController>()
  const busy: Record<Lane, number> = { library: 0, built: 0, generated: 0 }

  const ended = (id: number) => {
    making.value = making.value.filter((one) => one !== id)
    stopping.value = stopping.value.filter((one) => one !== id)
  }

  async function run(lane: Lane) {
    const one = waiting[lane].shift()
    if (!one) return
    busy[lane]++
    const controller = new AbortController()
    out.set(one.id, controller)
    try {
      await does.make(one, controller.signal)
    } catch (e) {
      if (!controller.signal.aborted && !isAbortError(e)) does.failed(one, e)
    } finally {
      out.delete(one.id)
      busy[lane]--
      ended(one.id)
      void run(lane)
    }
  }

  function start(some: T[]) {
    const fresh = some.filter(({ id }) => !making.value.includes(id))
    making.value = [...making.value, ...fresh.map(({ id }) => id)]
    for (const one of fresh) waiting[does.laneOf(one)].push(one)
    for (const lane of Object.keys(waiting) as Lane[]) {
      for (let free = AT_ONCE[lane] - busy[lane]; free > 0; free--) void run(lane)
    }
  }

  /** Stops one, or all of them. */
  function stop(id?: number) {
    for (const one of id === undefined ? [...making.value] : [id]) {
      const controller = out.get(one)
      if (controller) {
        if (!stopping.value.includes(one)) stopping.value = [...stopping.value, one]
        controller.abort()
        continue
      }
      for (const lane of Object.keys(waiting) as Lane[]) waiting[lane] = waiting[lane].filter((other) => other.id !== one)
      ended(one)
    }
  }
  onBeforeUnmount(() => stop())

  return { making, stopping, start, stop }
}
