/**
 * The star and the print button of a cell in the series raster and the series
 * wall. Both stood on the card's back without anything behind them: a press
 * changed nothing. Each cell is a run of its own, so the star keeps that run,
 * under the surface the raster stands on, and print puts that cell's picture
 * on paper.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'
import { useFavoritesStore } from '@/stores/favorites'
import type { RasterCell } from '@/composables/useRasterRun'
import type { SeriesGridColumn, SeriesRow } from '@/composables/useInterceptionSeries'
import InterceptionSeriesGrid from '../InterceptionSeriesGrid.vue'
import InterceptionSeriesWall from '../InterceptionSeriesWall.vue'

const printMedia = vi.fn()
vi.mock('@/lib/printMedia', () => ({ printMedia: (url: string) => printMedia(url) }))

/** The cell itself is not under test: a stand-in that passes its two events on. */
const CellStub = defineComponent({
  name: 'MediaGridCell',
  props: { url: String, runId: String, isFavorited: Boolean },
  emits: ['toggle-favorite', 'print', 'download'],
  setup(props, { emit }) {
    return () =>
      h('div', { class: 'cell-stub', 'data-favorited': String(props.isFavorited) }, [
        h('button', { class: 'star', onClick: () => emit('toggle-favorite') }),
        h('button', { class: 'print', onClick: () => emit('print') }),
      ])
  },
})

function cell(runId?: string): RasterCell {
  return { key: `k-${runId ?? 'none'}`, seed: 1, url: `/media/${runId ?? 'none'}.png`, blockedKey: '', failed: false, runId }
}

const row = {
  key: 'r1',
  reference: true,
  label: 'Row',
  request: null,
  text: '',
  segments: [],
  failedKey: '',
} as unknown as SeriesRow

function column(cells: RasterCell[]): SeriesGridColumn {
  return { id: 'sd35_large', label: 'SD 3.5', cells }
}

const common = {
  rows: [row],
  notYetRunLabel: '',
  adapted: {},
  note: () => '',
}

const global = { plugins: [i18n], stubs: { MediaGridCell: CellStub } }

beforeEach(() => {
  // The raster measures its own width; the test environment has no layout.
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  setActivePinia(createPinia())
  printMedia.mockReset()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('a cell of the series raster', () => {
  it('keeps its own run under the surface the raster stands on', async () => {
    const store = useFavoritesStore()
    const toggle = vi.spyOn(store, 'toggleFavorite').mockResolvedValue(true)
    const w = mount(InterceptionSeriesGrid, {
      props: { ...common, interceptedLabel: 'Text', columns: [column([cell('run_a')])], sourceView: 'latent-lab/interception-models' },
      global,
    })
    await w.find('.star').trigger('click')
    expect(toggle).toHaveBeenCalledWith('run_a', 'image', expect.any(String), 'anonymous', 'latent-lab/interception-models')
  })

  it('falls back to the lab as its surface when the page names none', async () => {
    const store = useFavoritesStore()
    const toggle = vi.spyOn(store, 'toggleFavorite').mockResolvedValue(true)
    const w = mount(InterceptionSeriesGrid, {
      props: { ...common, interceptedLabel: 'Text', columns: [column([cell('run_a')])] },
      global,
    })
    await w.find('.star').trigger('click')
    expect(toggle.mock.calls[0]?.[4]).toBe('latent-lab')
  })

  it('keeps nothing where the cell has no run yet', async () => {
    const store = useFavoritesStore()
    const toggle = vi.spyOn(store, 'toggleFavorite').mockResolvedValue(true)
    const w = mount(InterceptionSeriesGrid, {
      props: { ...common, interceptedLabel: 'Text', columns: [column([cell()])] },
      global,
    })
    await w.find('.star').trigger('click')
    expect(toggle).not.toHaveBeenCalled()
    expect(w.find('.cell-stub').attributes('data-favorited')).toBe('false')
  })

  it('prints the picture of that cell', async () => {
    const w = mount(InterceptionSeriesGrid, {
      props: { ...common, interceptedLabel: 'Text', columns: [column([cell('run_a')])] },
      global,
    })
    await w.find('.print').trigger('click')
    expect(printMedia).toHaveBeenCalledWith('/media/run_a.png')
  })
})

describe('a cell of the series wall', () => {
  it('keeps its own run and prints its own picture', async () => {
    const store = useFavoritesStore()
    const toggle = vi.spyOn(store, 'toggleFavorite').mockResolvedValue(true)
    const w = mount(InterceptionSeriesWall, {
      props: { ...common, column: column([cell('run_w')]), sourceView: 'latent-lab/aesthetic-poles' },
      global,
      slots: { 'row-card': () => null },
    })
    await w.find('.star').trigger('click')
    expect(toggle).toHaveBeenCalledWith('run_w', 'image', expect.any(String), 'anonymous', 'latent-lab/aesthetic-poles')
    await w.find('.print').trigger('click')
    expect(printMedia).toHaveBeenCalledWith('/media/run_w.png')
  })
})
