/** What is on its way into the scene (composables/useScene3dMaking.ts). */
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { defineComponent, h } from 'vue'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { useScene3dMaking, type Lane } from '../useScene3dMaking'

interface One { id: number; lane: Lane }
const one = (id: number, lane: Lane = 'built'): One => ({ id, lane })

describe('what is on its way into the scene', () => {
  let begun: number[]
  let ends: Record<number, (cause?: Error) => void>
  let failed: number[]
  let its: ReturnType<typeof useScene3dMaking<One>>
  let wrapper: VueWrapper

  beforeEach(() => {
    begun = []
    ends = {}
    failed = []
    wrapper = mount(defineComponent({
      setup() {
        its = useScene3dMaking<One>({
          laneOf: ({ lane }) => lane,
          make: ({ id }, signal) => {
            begun.push(id)
            return new Promise((go, no) => {
              ends[id] = (cause) => (cause ? no(cause) : go())
              signal.addEventListener('abort', () => no(Object.assign(new Error(), { name: 'AbortError' })))
            })
          },
          failed: ({ id }) => { failed.push(id) },
        })
        return () => h('div')
      },
    }))
  })
  afterEach(() => wrapper.unmount())

  it('lets no kind wait for another, and starts the next where one has ended', async () => {
    its.start([one(1), one(2), one(3), one(4), one(5, 'library'), one(6, 'generated'), one(7, 'generated')])
    expect(begun).toEqual([5, 1, 2, 3, 6])
    expect(its.making.value).toEqual([1, 2, 3, 4, 5, 6, 7])
    ends[2]!()
    await flushPromises()
    expect(begun.at(-1)).toBe(4)
    expect(its.making.value).not.toContain(2)
  })

  it('goes on after one that did not come about', async () => {
    its.start([one(1), one(2), one(3), one(4)])
    ends[1]!(new Error('no'))
    await flushPromises()
    expect([failed, begun]).toEqual([[1], [1, 2, 3, 4]])
  })

  it('starts nothing twice', () => {
    its.start([one(1)])
    its.start([one(1), one(2)])
    expect(begun).toEqual([1, 2])
  })

  it('stops one, one that waits its turn, and all, and calls none of it a failure', async () => {
    its.start([one(1), one(2), one(3), one(4), one(5)])
    its.stop(5)
    expect(its.making.value).toEqual([1, 2, 3, 4])
    its.stop(1)
    expect(its.stopping.value).toEqual([1])
    await flushPromises()
    expect([its.making.value, its.stopping.value, begun]).toEqual([[2, 3, 4], [], [1, 2, 3, 4]])
    its.stop()
    await flushPromises()
    expect([its.making.value, failed]).toEqual([[], []])
  })
})
