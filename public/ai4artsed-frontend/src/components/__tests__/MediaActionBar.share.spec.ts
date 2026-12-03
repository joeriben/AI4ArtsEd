/**
 * The share button of the action row (components/MediaActionBar.vue): it
 * stands beside the star, says whether the run is shared with the course, and
 * either talks to the favourites store itself or leaves the press to the
 * surface (`customShare`). Mounted without a router, as a unit test is.
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import i18n from '@/i18n'
import MediaActionBar from '../MediaActionBar.vue'
import { useFavoritesStore } from '@/stores/favorites'

beforeEach(() => {
  setActivePinia(createPinia())
})

function bar(props: Record<string, unknown>) {
  return mount(MediaActionBar, { props, global: { plugins: [i18n] } })
}

/** The share button: the one right after the star. */
function shareButton(w: ReturnType<typeof bar>) {
  return w.findAll('button.action-btn')[1]!
}

describe('the share button', () => {
  it('stands beside the star and is dim without a run', () => {
    const w = bar({ mediaType: 'image', runId: null })
    const btn = shareButton(w)
    expect(btn.attributes('disabled')).toBeDefined()
    expect(btn.attributes('title')).toBe(i18n.global.t('gallery.share'))
  })

  it('reads the store where the surface says nothing', async () => {
    const store = useFavoritesStore()
    store.favorites = [{
      run_id: 'run_a', added_at: '', thumbnail_url: '', media_type: 'image',
      user_id: 'anonymous', user_note: '', may_change: true, shared: true,
    }]
    const w = bar({ mediaType: 'image', runId: 'run_a' })
    expect(shareButton(w).classes()).toContain('shared')
    expect(shareButton(w).attributes('title')).toBe(i18n.global.t('gallery.unshare'))
  })

  it('takes the surface’s word over the store', () => {
    const w = bar({ mediaType: 'image', runId: 'run_a', isShared: true })
    expect(shareButton(w).classes()).toContain('shared')
  })

  it('calls the store with the bare run id', async () => {
    const store = useFavoritesStore()
    const toggle = vi.spyOn(store, 'toggleShare').mockResolvedValue(true)
    const w = bar({ mediaType: 'image', runId: '/api/media/image/run_a/0' })
    await shareButton(w).trigger('click')
    expect(toggle).toHaveBeenCalledTimes(1)
    expect(toggle.mock.calls[0]![0]).toBe('run_a')
    expect(toggle.mock.calls[0]![1]).toBe('image')
    expect(w.emitted('toggle-share')).toBeUndefined()
  })

  it('leaves the press to the surface with customShare', async () => {
    const store = useFavoritesStore()
    const toggle = vi.spyOn(store, 'toggleShare').mockResolvedValue(true)
    const w = bar({ mediaType: 'image', runId: 'run_a', customShare: true })
    await shareButton(w).trigger('click')
    expect(w.emitted('toggle-share')).toHaveLength(1)
    expect(toggle).not.toHaveBeenCalled()
  })

  it('is disabled where the run is kept by someone else', () => {
    const w = bar({ mediaType: 'image', runId: 'run_a', keepDisabled: true })
    expect(shareButton(w).attributes('disabled')).toBeDefined()
  })
})

describe('the row on a picture', () => {
  it('carries Keep and Share and no Forward button', () => {
    const w = bar({ mediaType: 'image', runId: 'run_a' })
    const titles = w.findAll('button.action-btn').map((b) => b.attributes('title'))
    const t = i18n.global.t
    expect(titles).toEqual([
      t('gallery.favorite'),
      t('gallery.share'),
      t('mediaOutput.download'),
      t('mediaOutput.print'),
      t('mediaOutput.analyze'),
    ])
    expect(w.props()).not.toHaveProperty('canForward')
    expect(w.props()).not.toHaveProperty('forwardTitle')
  })
})
