import { describe, it, expect, vi, beforeEach } from 'vitest'

/**
 * What the card beside a model says, reckoned from the output chunk's values
 * as the t2x page reckoned them (see composables/useOutputCards.ts and
 * docs/QUALITAETSSTUFEN_MODELLE.md).
 *
 * The module keeps its cache at module level, so each test takes a fresh copy
 * of it and of the mocked question.
 */
const getOutputCards = vi.fn()
vi.mock('@/services/api', () => ({ getOutputCards: (ids: string[]) => getOutputCards(ids) }))

async function fresh() {
  vi.resetModules()
  return (await import('../useOutputCards')).useOutputCards()
}

function card(d: string | number | null, vram: number | null = null, q: number | null = null) {
  return { name: { en: 'Name', de: 'Name' }, quality_rating: q, estimated_duration_seconds: d, gpu_vram_mb: vram }
}

async function infoOf(d: string | number | null, vram: number | null = null, q: number | null = null) {
  getOutputCards.mockResolvedValueOnce({ x: card(d, vram, q) })
  const m = await fresh()
  m.ensure(['x'])
  await vi.waitFor(() => expect(m.infoFor('x', 'en')).toBeDefined())
  return m.infoFor('x', 'en')!
}

describe('useOutputCards — the card beside a model', () => {
  beforeEach(() => getOutputCards.mockReset())

  it('keeps a range as it stands and takes the speed from its lower bound', async () => {
    const i = await infoOf('12-40', 28000, 3)
    expect(i).toEqual({ name: 'Name', stars: { quality: 3, speed: 5 }, seconds: '12-40' })
  })

  it('reads a range written with an en dash', async () => {
    expect((await infoOf('10–30')).seconds).toBe('10-30')
  })

  it('adds the load time to a single figure once it is three seconds or more', async () => {
    expect((await infoOf('12', 28000)).seconds).toBe('12-40')
    expect((await infoOf('12', 2000)).seconds).toBe('12')
    expect((await infoOf('12', null)).seconds).toBe('12')
  })

  it('draws the t2x line: five stars up to 18 s, one from 73 s', async () => {
    expect((await infoOf('18')).stars?.speed).toBe(5)
    expect((await infoOf('19')).stars?.speed).toBe(4)
    expect((await infoOf('30-240')).stars?.speed).toBe(4)
    expect((await infoOf('72')).stars?.speed).toBe(2)
    expect((await infoOf('73')).stars?.speed).toBe(1)
    expect((await infoOf('180-240')).stars?.speed).toBe(1)
  })

  it('shows neither speed nor time for 0, nothing, or no number', async () => {
    for (const d of ['0', 0, null, 'n/a']) {
      const i = await infoOf(d)
      expect(i.stars?.speed).toBeUndefined()
      expect(i.seconds).toBeUndefined()
    }
  })

  it('leaves the quality out where the chunk sets none', async () => {
    expect((await infoOf('12')).stars?.quality).toBeUndefined()
  })

  it("stands under the register's name and facts where the chunk's values did not come", async () => {
    getOutputCards.mockResolvedValueOnce({})
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: () => Promise.resolve({
      models: {},
      profiles: {
        roles: [], place_roles: {}, aliases: {},
        families: { stable_diffusion: { maker: 'Stability AI', country: 'GB', sources: [], variants: ['sd35_large'] } },
        variants: { sd35_large: { name: 'Stable Diffusion 3.5 Large', year: 2024, openness: 'weights', family_id: 'stable_diffusion' } },
      },
    }) }))
    const m = await fresh()
    const { registerLoaded } = await import('../useModelRegister')
    m.ensure(['sd35_large'])
    await registerLoaded()
    const t = (k: string) => k
    expect(m.infoFor('sd35_large', 'en', t)).toEqual({
      name: 'Stable Diffusion 3.5 Large',
      line: 'Stability AI · 2024',
      mark: { level: 'partial', text: 'modelInfo.openness.weights' },
      modelKey: 'sd35_large',
    })
    expect(m.infoFor('no model', 'en', t)).toBeUndefined()
    vi.unstubAllGlobals()
  })

  it('names the configured model where a config is named after what it writes', async () => {
    getOutputCards.mockResolvedValueOnce({ p5js_code: card('0') })
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: () => Promise.resolve({
      models: {},
      configured: { coding: 'local/coder' },
      profiles: {
        roles: [], place_roles: {}, aliases: { p5js_code: '@active_coding_model' },
        families: { f: { maker: 'Maker', country: 'DE', sources: [], variants: ['coder'] } },
        variants: { coder: { name: 'Coder 1', year: 2026, openness: 'weights', family_id: 'f' } },
      },
    }) }))
    const m = await fresh()
    const { registerLoaded } = await import('../useModelRegister')
    m.ensure(['p5js_code'])
    await registerLoaded()
    await vi.waitFor(() => expect(m.infoFor('p5js_code', 'en', (k: string) => k)?.name).toBe('Name'))
    expect(m.infoFor('p5js_code', 'en', (k: string) => k)?.line).toBe('Coder 1 · Maker · 2026')
    vi.unstubAllGlobals()
  })

  it('asks for a config once, and again after a failed question', async () => {
    const m = await fresh()
    getOutputCards.mockRejectedValueOnce(new Error('down'))
    m.ensure(['x'])
    await vi.waitFor(() => expect(getOutputCards).toHaveBeenCalledTimes(1))
    await new Promise((r) => setTimeout(r, 0))
    getOutputCards.mockResolvedValueOnce({ x: card('12') })
    m.ensure(['x'])
    await vi.waitFor(() => expect(m.infoFor('x', 'en')).toBeDefined())
    m.ensure(['x'])
    expect(getOutputCards).toHaveBeenCalledTimes(2)
  })
})
