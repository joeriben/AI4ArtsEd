/**
 * What was said and changed in the 3D window (components/Scene3dEditor.vue),
 * in one line: the messages, the answers, and every change with the state of
 * the scene before and after it, whether a hand made it, a message or the list
 * of objects (composables/useScene3dWanted.ts).
 *
 * The line has a place it stands at. Taking a change back moves that place in
 * front of it, so everything later goes back with it; doing it again moves the
 * place behind it. What lies behind the place stays readable until something
 * new is said or changed, which takes its place.
 *
 * A message and the change it led to go back together. A message before a
 * change made by hand has nothing to do with that change and stays.
 *
 * Nothing here knows what a state is: the stage takes and restores it.
 */
import { computed, ref, shallowRef } from 'vue'

export interface SaidLine {
  id: number
  role: 'user' | 'assistant'
  content: string
  /** What was selected when it was said. */
  about?: string
}

export interface ChangeLine<S> {
  id: number
  role: 'entry'
  by: 'hand' | 'dialogue' | 'list'
  /** The thing, and what happened to it, as the window measured it. */
  what: string
  did: string
  before: S
  after: S
  /** The change a message took back. */
  takesBack?: number
}

export type SceneLine<S> = SaidLine | ChangeLine<S>
type Unnumbered<T> = T extends unknown ? Omit<T, 'id'> : never

export function useScene3dHistory<S>() {
  const lines = shallowRef<SceneLine<S>[]>([])
  /** How many of the lines hold. */
  const at = ref(0)
  let next = 1

  function add(...more: Unnumbered<SceneLine<S>>[]) {
    const numbered = more.map((line) => ({ ...line, id: next++ }) as SceneLine<S>)
    lines.value = [...lines.value.slice(0, at.value), ...numbered]
    at.value = lines.value.length
  }

  /** The press on a change: back in front of it, or behind it again. The state
   *  the scene takes, null where the line is no change. */
  function turnTo(index: number): S | null {
    const line = lines.value[index]
    if (!line || line.role !== 'entry') return null
    if (index < at.value) {
      let place = index
      if (line.by === 'dialogue') {
        while (place > 0 && lines.value[place - 1]!.role !== 'entry') place--
      }
      at.value = place
      return line.before
    }
    // What was said after it comes back with it, up to the next change; the
    // words that led to a change still taken back stay with that change.
    let place = index + 1
    while (place < lines.value.length && lines.value[place]!.role !== 'entry') place++
    const following = lines.value[place]
    if (following?.role === 'entry' && following.by === 'dialogue') {
      place = index + 1
      while (lines.value[place]?.role === 'assistant') place++
    }
    at.value = place
    return line.after
  }

  /** The last change that holds and has not been taken back by a message. */
  function lastChange(): ChangeLine<S> | null {
    const gone = new Set<number>()
    for (let i = at.value - 1; i >= 0; i--) {
      const line = lines.value[i]!
      if (line.role !== 'entry') continue
      if (line.takesBack !== undefined) gone.add(line.takesBack)
      else if (!gone.has(line.id)) return line
    }
    return null
  }

  /** What holds, as the dialogue is sent it (services/scene3d.py, WHO). */
  function transcript(): { who: string; text: string }[] {
    return lines.value.slice(0, at.value).map((line) => line.role === 'entry'
      ? { who: line.by, text: `${line.what}: ${line.did}` }
      : { who: line.role, text: line.content })
  }

  const changed = computed(() => lines.value.some((line) => line.role === 'entry'))

  return { lines, at, changed, add, turnTo, lastChange, transcript }
}
