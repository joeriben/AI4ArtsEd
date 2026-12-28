/**
 * The print sheet with its band (2026-12-23): what stands on it, which words
 * of the run stand below, and that the marking goes onto the band and not into
 * the picture. The band itself is drawn on a canvas, which this environment
 * has none of; its lines and its place on the sheet are read here.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'
import { useLabAuthStore, type PrintBand } from '@/stores/labAuth'

vi.mock('@/composables/useModelRegister', () => ({
  registerLoaded: async () => undefined,
  profileFor: (id: string) => (id === 'sd35_large' ? { name: 'Stable Diffusion 3.5 Large' } : null),
}))

import { BAND_PARTS, bandLines, runSheet, signOnPaper } from '../printBand'
import { printMedia } from '../printMedia'

const RECORD = {
  made_at: '2026-12-23T14:32:00',
  models: ['flux2', 'sd35_large'],
  seed: 123456,
  steps: 25,
  cfg: 4.5,
  original: 'Ein Haus',
  interception: 'Ein Haus,\n\nlang beschrieben',
  prompt: 'A house, described at length',
}

let record: Record<string, unknown> | null
const asked: string[] = []

/** The window a press opens; its pictures arrive as soon as they are asked for. */
function press(url: string, parts: PrintBand, known = {}) {
  useLabAuthStore().printBand = parts
  const doc = document.implementation.createHTMLDocument('')
  const print = vi.fn()
  vi.stubGlobal('open', vi.fn(() => ({ document: doc, print })))
  const make = doc.createElement.bind(doc)
  vi.spyOn(doc, 'createElement').mockImplementation(((tag: string) => {
    const made = make(tag)
    if (tag === 'img') {
      Object.defineProperty(made, 'src', {
        get: () => made.getAttribute('src'),
        set: (to: string) => {
          made.setAttribute('src', to)
          setTimeout(() => (made as HTMLImageElement).onload?.(new Event('load')))
        },
      })
    }
    return made
  }) as typeof doc.createElement)
  printMedia(url, known)
  return { doc, print }
}

const words = (doc: Document) =>
  [...doc.querySelectorAll('.words h2')].map((head) => {
    const said = head.nextElementSibling as HTMLElement
    return [head.textContent, said.textContent, said.style.getPropertyValue('-webkit-line-clamp')]
  })

beforeEach(() => {
  setActivePinia(createPinia())
  i18n.global.locale.value = 'en'
  record = { ...RECORD }
  asked.length = 0
  vi.stubGlobal('fetch', vi.fn(async (url: string) => {
    asked.push(url)
    if (url.startsWith('/api/media/sheet/')) return { ok: record !== null, json: async () => record }
    return { ok: true, json: async () => ({ disclosed: true, digital_source_type: 'x/trainedAlgorithmicMedia' }) }
  }))
})
afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('the lines of the band', () => {
  it('name the numbers, the model by its own name, and the time', async () => {
    const lines = await bandLines(RECORD, BAND_PARTS)
    expect(lines[0]).toEqual([
      { label: 'Steps', value: '25' }, { label: 'CFG', value: '4.5' }, { label: 'Seed', value: '123456' },
    ])
    expect(lines[1]).toEqual([{ label: 'Model', value: 'Stable Diffusion 3.5 Large' }])
    expect(lines[2]![0]!.value).toContain('2026')
    expect(lines).toHaveLength(3)
  })

  it('leave out what is switched off, and what the run does not record', async () => {
    expect(await bandLines(RECORD, ['original'])).toEqual([])
    expect(await bandLines({ seed: 0, steps: null, models: ['unknown'], made_at: 'never' }, BAND_PARTS))
      .toEqual([[{ label: 'Seed', value: '0' }]])
    expect(await bandLines({}, BAND_PARTS)).toEqual([])
  })
})

describe('the record', () => {
  it('is asked for by the address of the picture, and by the run where the page holds the bytes', async () => {
    await runSheet('/api/media/image/run_7/2')
    await runSheet('data:image/png;base64,AAAA', 'run_8')
    await runSheet('data:image/png;base64,AAAA', 'run_8', 'p5')
    expect(asked).toEqual([
      '/api/media/sheet/run_7/2?type=image', '/api/media/sheet/run_8?type=image', '/api/media/sheet/run_8?type=p5',
    ])
    expect(await runSheet('data:image/png;base64,AAAA')).toEqual({})
    record = null
    expect(await runSheet('/api/media/image/run_9')).toEqual({})
  })

  it('counts a picture of a run that cannot be asked as generated', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => { throw new Error('offline') }))
    vi.spyOn(console, 'error').mockImplementation(() => undefined)
    expect(await signOnPaper('/api/media/image/run_offline/0')).toBe('generated')
    expect(await signOnPaper('data:image/png;base64,AAAA')).toBe('generated')
  })
})

describe('the sheet', () => {
  it('shows the stored picture with both texts cut to their lines', async () => {
    useLabAuthStore().aiSign = 'chip'
    const { doc, print } = press('/api/media/image/run_7/0', [...BAND_PARTS])
    await vi.waitFor(() => expect(print).toHaveBeenCalledTimes(1))
    expect(doc.querySelector('.picture')!.getAttribute('src')).toBe('/api/media/image/run_7/0')
    expect(words(doc)).toEqual([
      ['ORIGINAL PROMPT', 'Ein Haus', '3'],
      ['INTERCEPTION RESULT', 'Ein Haus, lang beschrieben', '5'],
    ])
  })

  it('gives a single text all the lines, and calls words nothing was made of the prompt', async () => {
    const one = press('/api/media/image/run_7/0', ['interception'])
    await vi.waitFor(() => expect(one.print).toHaveBeenCalled())
    expect(words(one.doc)).toEqual([['INTERCEPTION RESULT', 'Ein Haus, lang beschrieben', '8']])
    record = { ...RECORD, interception: '' }
    const other = press('/api/media/image/run_7/1', [...BAND_PARTS])
    await vi.waitFor(() => expect(other.print).toHaveBeenCalled())
    expect(words(other.doc)).toEqual([['PROMPT', 'Ein Haus', '8']])
  })

  it('stands without words where none are switched on or recorded', async () => {
    const off = press('/api/media/image/run_7/0', ['model'])
    await vi.waitFor(() => expect(off.print).toHaveBeenCalled())
    expect(off.doc.querySelector('.words')).toBeNull()
    record = null
    const none = press('/api/media/image/run_7/0', [...BAND_PARTS])
    await vi.waitFor(() => expect(none.print).toHaveBeenCalled())
    expect(none.doc.querySelector('.words')).toBeNull()
  })

  it('is the signed picture alone where the band is switched off', () => {
    useLabAuthStore().aiSign = 'band'
    const { doc } = press('/api/media/image/run_7/0', null)
    expect(doc.querySelector('.sheet')).toBeNull()
    expect(doc.querySelector('img')!.getAttribute('src')).toBe('/api/media/image/run_7/0?sign=en&form=band')
  })
})
