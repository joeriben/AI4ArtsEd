/**
 * A square cell whose run is out carries the card from the first moment, and
 * with it the card's own border. The cell's placeholder border steps aside at
 * the same moment, so the forming picture never stands inside two frames.
 */
import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia } from 'pinia'
import i18n from '@/i18n'
import MediaGridCell from '../MediaGridCell.vue'

const global = {
  plugins: [i18n, createPinia()],
  stubs: { FlowCard: true, MediaFullscreen: true },
}

describe('the plate of a grid cell', () => {
  it('stands while nothing is out and nothing has come', () => {
    const w = mount(MediaGridCell, { props: { url: '' }, global })
    expect(w.classes()).not.toContain('filled')
  })

  it('steps aside as soon as a run is out for the cell', () => {
    const w = mount(MediaGridCell, { props: { url: '', isExecuting: true }, global })
    expect(w.classes()).toContain('filled')
  })

  it('steps aside once the medium is there', () => {
    const w = mount(MediaGridCell, { props: { url: '/media/a.png' }, global })
    expect(w.classes()).toContain('filled')
  })
})
