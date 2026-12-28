/**
 * Whether the page asks for the signed copy, and of what (2026-12-23).
 *
 * The server signs on the way out where the address carries `sign=<language>`
 * and `form=chip|band`; bytes the page holds are sent there. Without the
 * course leader's setting nothing of it happens.
 */
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'
import { useLabAuthStore } from '@/stores/labAuth'
import { signWish, signedAddress } from '../aiSign'
import { downloadMedia } from '../downloadMedia'
import { printMedia } from '../printMedia'
import { downloadMarkedBlob } from '@/composables/useMediaMarking'

const names: string[] = []
const asked: Array<[string, RequestInit | undefined]> = []

/** What the server answers: the bytes, under a name that says how it went. */
function serve(disposition = 'inline; filename=run_7.png', body = 'signed') {
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
    asked.push([url, init])
    return {
      ok: true, status: 200, statusText: 'OK',
      blob: async () => new Blob([body], { type: 'image/png' }),
      headers: new Headers({ 'Content-Disposition': disposition }),
    }
  }))
}

function set(form: 'chip' | 'band' | null) {
  useLabAuthStore().aiSign = form
}

beforeAll(() => {
  if (typeof Blob.prototype.arrayBuffer !== 'function') {
    Blob.prototype.arrayBuffer = function (this: Blob) {
      return new Promise<ArrayBuffer>((resolve, reject) => {
        const reader = new FileReader()
        reader.onload = () => resolve(reader.result as ArrayBuffer)
        reader.onerror = () => reject(reader.error)
        reader.readAsArrayBuffer(this)
      })
    }
  }
})

beforeEach(() => {
  setActivePinia(createPinia())
  i18n.global.locale.value = 'fr'
  names.length = 0
  asked.length = 0
  URL.createObjectURL = () => 'blob:x'
  URL.revokeObjectURL = () => undefined
  vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (this: HTMLAnchorElement) {
    names.push(this.download)
  })
})

afterEach(() => {
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

describe('signWish', () => {
  it('is the language of the interface and the form the course leader set', () => {
    expect(signWish()).toBeNull()
    set('chip')
    expect(signWish()).toEqual({ language: 'fr', form: 'chip' })
    set(null)
    expect(signWish()).toBeNull()
  })
})

describe('signedAddress', () => {
  it('asks this server for the signed copy, and leaves any other address alone', () => {
    const wish = { language: 'de', form: 'chip' } as const
    expect(signedAddress('/api/media/image/run_1/0', wish)).toBe('/api/media/image/run_1/0?sign=de&form=chip')
    expect(signedAddress('/api/parrot/sung/a?take=2', wish)).toBe('/api/parrot/sung/a?take=2&sign=de&form=chip')
    expect(signedAddress('/exports/json/a/run_1/final/x.png', { language: 'zh-hant', form: 'band' }))
      .toBe('/exports/json/a/run_1/final/x.png?sign=zh-hant&form=band')
    for (const other of ['https://upload.wikimedia.org/a.jpg', '/logos/a.png', '/api/commons/image?u=1']) {
      expect(signedAddress(other, wish)).toBe(other)
    }
  })
})

describe('what somebody takes home', () => {
  it('is the file as it lies without the switch', async () => {
    set(null)
    serve()
    await downloadMedia('/api/media/image/run_7/0', 'flow.png')
    expect(asked.map(([url]) => url)).toEqual(['/api/media/image/run_7/0'])
  })

  it('is the signed copy of a file the server holds', async () => {
    set('band')
    serve()
    await downloadMedia('/api/media/image/run_7/0', 'flow.png')
    serve('inline; filename=run_7_ai_generated.glb')
    await downloadMedia('/api/media/3d/run_7', 'flow.png')
    expect(asked.map(([url]) => url)).toEqual([
      '/api/media/image/run_7/0?sign=fr&form=band', '/api/media/3d/run_7?sign=fr&form=band'])
    expect(names).toEqual(['flow.png', 'flow_ai_generated.png'])
  })

  it('is the signed copy of bytes the page holds or made itself', async () => {
    set('band')
    serve()
    await downloadMedia('data:image/png;base64,AAAA', 'lab.png')
    await downloadMarkedBlob(new Blob(['RIFF']), 'loop.wav')
    const posts = asked.filter(([url]) => url === '/api/media/sign')
    expect(posts).toHaveLength(2)
    for (const [, init] of posts) {
      expect(Object.fromEntries(init!.body as FormData)).toMatchObject({ language: 'fr', form: 'band' })
    }
    expect(names).toEqual(['lab.png', 'loop.wav'])
  })

  it('says it in the name where the signed copy could not be made', async () => {
    set('band')
    vi.spyOn(console, 'error').mockImplementation(() => undefined)
    vi.stubGlobal('fetch', vi.fn(async (url: string) => url.startsWith('data:')
      ? { ok: true, blob: async () => new Blob(['x'], { type: 'image/png' }), headers: new Headers() }
      : { ok: false, status: 502, statusText: 'Bad Gateway' }))
    await downloadMedia('data:image/png;base64,AAAA', 'lab.png')
    expect(names).toEqual(['lab_ai_generated.png'])
  })
})

describe('what goes onto paper', () => {
  it('is the signed copy as well', async () => {
    set('band')
    serve()
    const doc = document.implementation.createHTMLDocument('')
    vi.stubGlobal('open', vi.fn(() => ({ document: doc, print: vi.fn() })))
    printMedia('/api/media/image/run_7/0')
    expect(doc.querySelector('img')!.getAttribute('src')).toBe('/api/media/image/run_7/0?sign=fr&form=band')
    printMedia('data:image/png;base64,AAAA')
    await vi.waitFor(() => expect(doc.querySelectorAll('img')[1]!.getAttribute('src')).toBe('blob:x'))
  })
})
