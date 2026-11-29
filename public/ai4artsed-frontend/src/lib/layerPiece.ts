import { defineAsyncComponent, type Component } from 'vue'
import { STALE_CHUNK } from '../router'

const MARK = 'layer-reload:'

/** The addresses this page load is the reload for. A mark lives one page
 *  load: it is read and removed as this module loads, which App.vue does at
 *  every start, so a mark left by a reload that did not help cannot stop the
 *  reload after a later build. */
const reloadedFor = new Set<string>()
try {
  for (const key of Object.keys(sessionStorage)) {
    if (!key.startsWith(MARK)) continue
    reloadedFor.add(key.slice(MARK.length))
    sessionStorage.removeItem(key)
  }
} catch {
  // A browser that refuses the storage keeps no mark, and reloads nothing.
}

/**
 * A layer's content, loaded when the layer opens, as the route loaded it
 * before: it is not part of every page's bundle. A window opened before a
 * build asks for a piece that is no longer there (router/index.ts,
 * STALE_CHUNK); the layer would open empty and say nothing. So, as the router
 * does for a page, the window fetches itself anew, once, at the layer's
 * address. The mark is the layer's own: the router clears its mark as soon as
 * the reload arrives at the address, before the layer asks for its piece, and
 * a piece that is really missing reloaded the window for ever under the
 * router's mark (until 2026-11-22). On the page the reload opens, a piece
 * still missing is given up; once it has loaded, a later build reloads again.
 */
export function layerPiece(loader: () => Promise<Component | { default: Component }>, address: string) {
  return defineAsyncComponent({
    loader: () => (loader() as Promise<Component>).then((piece) => {
      reloadedFor.delete(address)
      return piece
    }),
    onError(error, _retry, fail) {
      if (STALE_CHUNK.test(String((error as Error)?.message ?? error))) {
        if (!reloadedFor.has(address)) {
          try {
            sessionStorage.setItem(MARK + address, '1')
          } catch {
            fail()
            return
          }
          window.location.assign(address)
          return
        }
        console.error('[LAYER] Piece still missing after a reload:', address, error)
      }
      fail()
    },
  })
}
