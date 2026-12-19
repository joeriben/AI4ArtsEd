import { mount } from '@vue/test-utils'
import { readFileSync } from 'node:fs'
import { describe, expect, it, vi } from 'vitest'
import i18n from '@/i18n'
import { en } from '@/i18n/en'
vi.mock('@/composables/useLazyMedia', () => ({ vLazyMedia: {} }))
import Scene3dLibrary, { type ShelfThing } from '../Scene3dLibrary.vue'

const catalogue = JSON.parse(readFileSync('../../devserver/config/scene3d_library.json', 'utf8')) as {
  things: { id: string; folder: string; parts?: [string, string][] }[]
}
const thing = (id: string, name: string, folder?: string): ShelfThing => ({ id, name, folder, hint: '' })
const open = (folders: string[] = []) => {
  ;(i18n.global.locale as unknown as { value: string }).value = 'en'
  const box = mount(Scene3dLibrary, {
    props: {
      own: [thing('run_1', 'a fox of light')],
      things: [
        thing('a', 'Armchair', 'furniture/chairs'), thing('b', 'Barber’s chair', 'furniture/chairs'),
        thing('c', 'Café table', 'furniture/tables'), thing('d', 'Desk lamp', 'lamps'),
      ],
      fetching: [],
      open: folders,
      'onUpdate:open': (next: string[]) => box.setProps({ open: next }),
    },
    global: { plugins: [i18n] },
  })
  return box
}
const read = (box: ReturnType<typeof open>) => box.findAll('li').map((li) => li.text().replace(/^3D|×$/g, ''))

describe('the library of the 3D window', () => {
  it('shows what was drawn in, and the folders closed, each with its number of objects', async () => {
    const box = open()
    expect(read(box)).toEqual(['a fox of light', 'Furniture3', 'Lamps1'])
    await box.findAll('.s3b-folder')[0]!.trigger('click')
    expect(read(box)).toEqual(['a fox of light', 'Furniture3', 'Chairs and armchairs2', 'Tables1', 'Lamps1'])
    await box.findAll('.s3b-folder')[1]!.trigger('click')
    expect(read(box).slice(2, 5)).toEqual(['Chairs and armchairs2', 'Armchair', 'Barber’s chair'])
    await box.findAll('.s3b-folder')[0]!.trigger('click')
    expect(read(box)).toEqual(['a fox of light', 'Furniture3', 'Lamps1'])
  })

  it('finds objects by their name and by their folder, whatever is open', async () => {
    const box = open()
    const find = async (text: string) => { await box.find('input').setValue(text); return read(box) }
    expect(await find('cafe')).toEqual(['Café table'])
    expect(await find('CHAIR')).toEqual(['Armchair', 'Barber’s chair'])
    expect(await find('lamp')).toEqual(['Desk lamp'])
    expect(await find('fox')).toEqual(['a fox of light'])
    expect(await find('zebra')).toEqual([])
    expect(box.text()).toContain('Nothing found')
    await box.find('input').trigger('keydown', { key: 'Escape' })
    expect(read(box)).toHaveLength(3)
  })

  it('has a name for every object, every folder and every part', () => {
    const words = (en as any).x2xFlow.scene3d
    const named = (list: Record<string, string>, keys: string[]) => keys.filter((key) => !list[key])
    expect(named(words.things, catalogue.things.map(({ id }) => id))).toEqual([])
    expect(named(words.folders, catalogue.things.flatMap(({ folder }) => folder.split('/')))).toEqual([])
    expect(named(words.parts, catalogue.things.flatMap(({ parts = [] }) => parts.map(([, word]) => word)))).toEqual([])
  })
})
