/**
 * The favourites strip in a window that takes favourites (components/
 * FooterGallery.vue, stores/favorites.ts `galleryHost`): the one strip moves
 * into the window, lends out what the window takes, and goes back.
 */
import { describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'

vi.mock('vue-router', async (original) => ({ ...(await original<object>()), useRouter: () => ({ push() {} }) }))
vi.mock('@/composables/useLazyMedia', () => ({
  vLazyMedia: { mounted: (el: HTMLImageElement, { value }: { value: string }) => { el.src = value } },
}))

import FooterGallery from '../FooterGallery.vue'
import { useFavoritesStore, type FavoriteItem } from '@/stores/favorites'

const kept = (run_id: string, media_type: FavoriteItem['media_type'], more: Partial<FavoriteItem> = {}): FavoriteItem => ({
  run_id, media_type, added_at: '', thumbnail_url: `/${run_id}`, user_id: '', user_note: '', exists: true, ...more,
})

describe('the favourites in a window', () => {
  it('stands in the window as long as it is open, and lends out what the window takes', async () => {
    setActivePinia(createPinia())
    const store = useFavoritesStore()
    vi.spyOn(store, 'loadFavorites').mockResolvedValue()
    store.isGalleryExpanded = true
    store.favorites = [kept('model', '3d', { preview_url: '/small' }), kept('sound', 'audio'), kept('lost', 'image', { exists: false })]
    const wrapper = mount(FooterGallery, { attachTo: document.body, global: { plugins: [i18n], stubs: { MediaFullscreen: true } } })
    const el = document.body.appendChild(document.createElement('section'))
    const strip = () => document.querySelector('.footer-gallery')!
    const drawn = () => [...strip().querySelectorAll('.gallery-item')].map((plate) => plate.getAttribute('draggable'))

    expect(drawn()).toEqual(['true', 'true', 'true'])
    expect(strip().querySelector('img')!.getAttribute('src')).toBe('/small')
    store.galleryHost = { el, takes: (kind) => kind === '3d' || kind === 'image' }
    await flushPromises()
    expect(el.contains(strip())).toBe(true)
    expect(document.querySelectorAll('.footer-gallery')).toHaveLength(1)
    expect(drawn()).toEqual(['true', 'false', 'false'])
    store.galleryHost = null
    await flushPromises()
    expect(el.contains(strip())).toBe(false)
    expect(strip()).not.toBeNull()
    wrapper.unmount()
  })
})
