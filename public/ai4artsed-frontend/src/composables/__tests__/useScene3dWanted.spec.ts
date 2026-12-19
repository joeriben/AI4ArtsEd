import { beforeEach, describe, expect, it } from 'vitest'
import { BUILT, useScene3dWanted, type ListedObject } from '../useScene3dWanted'

const object = (name: string, more: Partial<ListedObject> = {}): ListedObject =>
  ({ name, what: '', size: [1, 1, 1], count: 1, library: null, ...more })

let scene: { id: string }[]
let list: ReturnType<typeof useScene3dWanted>
beforeEach(() => {
  scene = []
  list = useScene3dWanted(() => scene)
})

describe('the list of objects a scene is made from', () => {
  it('takes what the library holds where it was found, and has the rest built', () => {
    list.add([object('Desk', { library: 'desk' }), object('Lamp')], 'A study.')
    expect(list.entries.value.map(({ source, found, text }) => [source, found, text]))
      .toEqual([['desk', 'desk', 'A study.'], [BUILT, null, 'A study.']])
  })

  it('keeps apart what two descriptions call their first object', () => {
    list.add([object('Desk'), object('Lamp', { on: 1 })], 'a')
    list.add([object('Bed'), object('Cat', { on: 1 })], 'b')
    const [desk, lamp, bed, cat] = list.entries.value
    expect([lamp!.on, cat!.on]).toEqual([desk!.id, bed!.id])
  })

  it('knows from the scene what is there: taken back, it is open again', () => {
    list.add([object('Desk', { count: 2 }), object('Lamp', { on: 1, count: 2 })], '')
    const [desk, lamp] = list.entries.value
    expect([list.open(desk!), list.near(lamp!.on, 0)]).toEqual([true, null])
    desk!.made = [['1'], ['2']]
    scene = [{ id: '1' }, { id: '2' }]
    expect(list.open(desk!)).toBe(false)
    // A lamp for each desk, and the third on the first again.
    expect([0, 1, 2].map((n) => list.near(lamp!.on, n))).toEqual(['1', '2', '1'])
    scene = [{ id: '2' }]
    expect([0, 1].map((n) => list.near(lamp!.on, n))).toEqual(['2', '2'])
    scene = []
    expect(list.open(desk!)).toBe(true)
    list.strike(desk!.id)
    expect(list.near(lamp!.on, 0)).toBeNull()
  })

  it('goes with the scene and comes back with it', () => {
    list.add([object('Desk', { count: 2 }), object('Lamp', { on: 1 })], '')
    list.entries.value[0]!.made = [['4'], ['9']]
    scene = [{ id: '3' }, { id: '4' }, { id: '9' }]
    const kept = JSON.parse(JSON.stringify(list.kept(scene.filter(({ id }) => id !== '9'))))
    const again = useScene3dWanted(() => [{ id: 'a' }, { id: 'b' }])
    again.bring(kept, ['a', 'b'])
    expect(again.entries.value[0]!.made).toEqual([['b']])
    expect([again.open(again.entries.value[0]!), again.open(again.entries.value[1]!)]).toEqual([false, true])
    again.addOne()
    expect(new Set(again.entries.value.map(({ id }) => id)).size).toBe(3)
  })
})
