/**
 * The list a scene of the 3D window is made from (components/Scene3dEditor.vue,
 * components/Scene3dWanted.vue, 2026-12-18): the single objects a description
 * names, as the server splits it (services/scene3d_list.py). The person strikes
 * objects out, rewrites and adds them, and says for each where it comes from;
 * the window makes them one at a time.
 *
 * Whether an object of the list is there is read from the scene and kept
 * nowhere: taken back, it is open again. A ground of the library is there while
 * it covers the floor.
 */
import { ref } from 'vue'
import type { Side } from '@/lib/scene3dSpace'

/** An object as the server lists it. `on`, `beside` and `facing` name an
 *  earlier one by its place in the list, counted from 1. */
export interface ListedObject {
  name: string
  what: string
  size: [number, number, number]
  count: number
  /** An object of the library that is of this kind. */
  library: string | null
  on?: number
  beside?: number
  side?: Side | 'around'
  facing?: number
}

/** Where an object comes from: built by the language model, made by the model
 *  for 3D objects, or a thing of the library, by its id. */
export const BUILT = '*built'
export const GENERATED = '*generated'

export interface Entry extends Omit<ListedObject, 'library'> {
  id: number
  /** What the library holds for it, as the split proposed it. */
  found: string | null
  source: string
  /** The description it came out of. */
  text: string
  /** What was made from it, one by one, by the ids of the things. */
  made: string[][]
}

/** The list as a scene carries it: with `made` as places among its things. */
export type KeptEntry = Omit<Entry, 'made'> & { made: number[][] }

export function useScene3dWanted(inScene: () => { id: string }[], ground: () => string = () => '') {
  const entries = ref<Entry[]>([])
  let next = 1

  function add(objects: ListedObject[], text: string) {
    const first = next
    entries.value.push(...objects.map(({ library, on, beside, facing, ...one }) => ({
      ...one,
      ...(on ? { on: first + on - 1 } : {}),
      ...(beside ? { beside: first + beside - 1 } : {}),
      ...(facing ? { facing: first + facing - 1 } : {}),
      id: next++, found: library, source: library ?? BUILT, text, made: [],
    })))
  }
  const addOne = () => add([{ name: '', what: '', size: [0.5, 0.5, 0.5], count: 1, library: null }], '')

  function strike(id: number) {
    entries.value = entries.value.filter((one) => one.id !== id)
  }

  /** What was made from an entry and is in the scene. */
  function there(entry: Entry): string[][] {
    const ids = new Set(inScene().map((thing) => thing.id))
    return entry.made.map((set) => set.filter((id) => ids.has(id))).filter((set) => set.length)
  }
  const open = (entry: Entry) => entry.source !== ground() && !there(entry).length

  /** What an entry refers to, for the nth of its objects: the lamp on the
   *  second of two desks is the second lamp. Null where it is not there. */
  function near(id: number | undefined, n: number): string | null {
    const other = entries.value.find((one) => one.id === id)
    const sets = other ? there(other) : []
    return sets.length ? sets[n % sets.length]![0]! : null
  }

  /** The list as it goes with a scene in which these things are kept. */
  function kept(things: { id: string }[]): KeptEntry[] {
    const places = new Map(things.map((thing, i) => [thing.id, i]))
    return entries.value.map((entry) => ({
      ...entry,
      made: entry.made.map((set) => set.flatMap((id) => places.get(id) ?? [])).filter((set) => set.length),
    }))
  }
  /** Takes the list of a scene that was opened again, with what stands in it. */
  function bring(list: KeptEntry[], things: string[]) {
    entries.value = list.map((entry) => ({
      ...entry, made: entry.made.map((set) => set.map((i) => things[i]).filter((id) => id !== undefined)),
    }))
    next = Math.max(0, ...list.map(({ id }) => id)) + 1
  }

  return { entries, add, addOne, strike, there, open, near, kept, bring }
}
