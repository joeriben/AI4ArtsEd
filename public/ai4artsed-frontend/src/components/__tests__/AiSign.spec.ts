/**
 * AiSign: which sign stands at which medium, and the room for the band
 * (2026-12-23). jsdom lays nothing out: the sizes below stand in for it.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { defineComponent, h } from 'vue'
import { createPinia, getActivePinia, setActivePinia } from 'pinia'
import { useLabAuthStore } from '@/stores/labAuth'
import AiSign from '../AiSign.vue'

let answers: Record<string, unknown> = {}
const asked: string[] = []

beforeEach(() => {
  setActivePinia(createPinia())
  asked.length = 0
  answers = {}
  vi.stubGlobal('fetch', vi.fn(async (url: string) => {
    asked.push(url)
    if (!(url in answers)) return { ok: false, status: 404, statusText: 'Not Found' }
    return { ok: true, json: async () => ({ sign: answers[url] }) }
  }))
})

afterEach(() => vi.unstubAllGlobals())

async function iconOf(src: string | null, form: 'chip' | 'band' | null = 'band'): Promise<string | null> {
  useLabAuthStore().aiSign = form
  const wrapper = mount(AiSign, { props: { src, at: 'row' }, global: { plugins: [getActivePinia()!] } })
  await flushPromises()
  const icon = wrapper.find('img')
  const alt = icon.exists() ? icon.attributes('alt')! : null
  wrapper.unmount()
  return alt
}

describe('AiSign', () => {
  it('stands nowhere where it is off, and asks nothing', async () => {
    expect(await iconOf('/api/media/image/run_1/0', null)).toBeNull()
    expect(await iconOf(null)).toBeNull()
    expect(asked).toEqual([])
  })

  it('is the sign the file of the run calls for, asked once', async () => {
    answers['/api/media/disclosure/run_2/0?type=image'] = 'generated'
    answers['/api/media/disclosure/run_3/0?type=image'] = 'modified'
    expect(await iconOf('/api/media/image/run_2/0')).toBe('AI generated')
    expect(await iconOf('/api/media/image/run_2/0')).toBe('AI generated')
    expect(await iconOf('/api/media/image/run_3/0')).toBe('AI modified')
    expect(asked).toHaveLength(2)
  })

  it('stands on no picture somebody brought in, also where nothing could be read', async () => {
    answers['/api/media/uploads/a1/disclosure'] = null
    answers['/api/media/uploads/a2/disclosure'] = 'generated'
    expect(await iconOf('/api/media/uploads/a1')).toBeNull()
    expect(await iconOf('/api/media/uploads/a2')).toBe('AI generated')
    expect(await iconOf('/api/media/uploads/gone')).toBeNull()
    // What a run made stays generated where its file could not be asked.
    expect(await iconOf('/api/media/audio/run_9')).toBe('AI generated')
  })

  it('reads bytes the page holds: a voice out of rules is no AI', async () => {
    const iptc = 'http://cv.iptc.org/newscodes/digitalsourcetype/'
    vi.stubGlobal('fetch', vi.fn(async (url: string) => ({
      ok: true,
      blob: async () => ({ arrayBuffer: async () => new TextEncoder().encode(`..${iptc}${url.replace(/^.*[:/]/, '')}..`).buffer }),
    })))
    expect(await iconOf('blob:algorithmicMedia')).toBeNull()
    expect(await iconOf('blob:trainedAlgorithmicMedia')).toBe('AI generated')
    expect(await iconOf('blob:compositeWithTrainedAlgorithmicMedia')).toBe('AI modified')
    // A photograph on its way up to the server stands here as `data:`.
    expect(await iconOf('blob:nothing')).toBeNull()
    // A step of a Latent Lab run is asked for its bytes as well, once.
    expect(await iconOf('/api/latent-lab/run/lab_1/part/trainedAlgorithmicMedia')).toBe('AI generated')
  })

  it('stands on nothing that was found, and on every song', async () => {
    vi.stubGlobal('fetch', vi.fn(async (url: string) => {
      asked.push(url)
      return { ok: true, blob: async () => ({ arrayBuffer: async () => new ArrayBuffer(8) }) }
    }))
    expect(await iconOf('https://upload.wikimedia.org/a.jpg')).toBeNull()
    expect(asked).toEqual([])
    expect(await iconOf('/api/commons/image?url=a.jpg')).toBeNull()
    expect(asked).toHaveLength(1)
    // The songs of a stack are not loaded for it.
    expect(await iconOf('/api/parrot/sung/abc?take=1')).toBe('AI generated')
    expect(asked).toHaveLength(1)
  })
})

describe('AiSign: chip and band', () => {
  /** A picture of 1000 px in a box of `width`, as high as wide, plus padding. */
  const Frame = defineComponent({
    props: { src: String, canvas: Boolean, film: Boolean },
    setup: (props) => () => h('div', [
      props.film
        ? h('video', { class: 'picture', controls: true })
        : h('img', { class: 'picture', src: props.src }),
      props.canvas ? h('canvas') : null,
      h(AiSign, { src: props.src }),
    ]),
  })
  let width = 400

  beforeEach(() => {
    width = 400
    const size = (name: string, of: (el: HTMLElement) => number) =>
      vi.spyOn(HTMLElement.prototype, name as 'clientWidth', 'get')
        .mockImplementation(function (this: HTMLElement) { return of(this) })
    const under = (el: HTMLElement) => parseFloat(el.style.paddingBottom) || 0
    size('clientWidth', () => width)
    size('offsetWidth', () => width)
    size('clientHeight', (el) => width + under(el))
    vi.spyOn(HTMLImageElement.prototype, 'naturalWidth', 'get').mockReturnValue(1000)
    vi.spyOn(HTMLImageElement.prototype, 'naturalHeight', 'get').mockReturnValue(1000)
    vi.spyOn(HTMLVideoElement.prototype, 'videoWidth', 'get').mockReturnValue(1000)
    vi.spyOn(HTMLVideoElement.prototype, 'videoHeight', 'get').mockReturnValue(1000)
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
    answers['/api/media/disclosure/run_20/0?type=image'] = 'generated'
    answers['/api/media/uploads/photo/disclosure'] = null
  })
  afterEach(() => vi.restoreAllMocks())

  async function framed(form: 'chip' | 'band', { canvas = false, film = false } = {}) {
    useLabAuthStore().aiSign = form
    const wrapper = mount(Frame, {
      props: { src: '/api/media/image/run_20/0', canvas, film }, global: { plugins: [getActivePinia()!] } })
    await flushPromises()
    const px = (name: string) => parseFloat(wrapper.find<HTMLElement>('.ai-sign').element.style.getPropertyValue(name))
    const room = (of = '.picture') => wrapper.find<HTMLElement>(of).element.style.paddingBottom
    return { wrapper, px, room }
  }

  it('lays the chip into the corner and leaves the picture its box', async () => {
    const { wrapper, px, room } = await framed('chip')
    expect(wrapper.find('.ai-sign.chip').exists()).toBe(true)
    expect(room()).toBe('')
    expect(px('width')).toBeLessThan(0.21 * 400)
    for (const [at, size] of [['left', 'width'], ['top', 'height']] as const) {
      const gap = 400 - px(at) - px(size)
      expect(gap).toBeGreaterThan(4)
      expect(gap).toBeLessThan(12)
    }
    wrapper.unmount()
  })

  it('stands under the timeline of a film with a control bar, in any size', async () => {
    for (width of [300, 1200]) {
      const { wrapper, px } = await framed('chip', { film: true })
      expect(width - px('top')).toBeLessThanOrEqual(20)
      expect(px('top') + px('height')).toBeLessThan(width)
      wrapper.unmount()
    }
  })

  it('puts the band under the picture, and a canvas over the picture goes along', async () => {
    const { wrapper, px, room } = await framed('band', { canvas: true })
    expect([px('left'), px('top'), px('width')]).toEqual([0, 400, 400])
    expect(room()).toBe(`${px('height')}px`)
    expect(room('canvas')).toBe(room())
    expect(px('height')).toBeGreaterThan(16)
    expect(px('height')).toBeLessThan(30)
    wrapper.unmount()
  })

  it('gives the room back: switched off, for a photograph, in the other form, and when it goes', async () => {
    const { wrapper, room } = await framed('band')
    const auth = useLabAuthStore()
    for (const other of [null, 'chip'] as const) {
      auth.aiSign = other
      await flushPromises()
      expect(room()).toBe('')
      auth.aiSign = 'band'
      await flushPromises()
      expect(room()).not.toBe('')
    }
    await wrapper.setProps({ src: '/api/media/uploads/photo' })
    await flushPromises()
    expect(room()).toBe('')
    await wrapper.setProps({ src: '/api/media/image/run_20/0' })
    await flushPromises()
    const picture = wrapper.find<HTMLElement>('.picture').element
    expect(picture.style.paddingBottom).not.toBe('')
    wrapper.unmount()
    expect(picture.style.paddingBottom).toBe('')
  })

  it('comes back whole when a card was drawn small and large again', async () => {
    const { wrapper, px, room } = await framed('band')
    const load = () => wrapper.find('.picture').trigger('load')
    width = 90
    await load()
    expect(room()).toBe('')
    expect(wrapper.find<HTMLElement>('.ai-sign').element.style.visibility).toBe('hidden')
    width = 400
    await load()
    expect(room()).toBe(`${px('height')}px`)
    expect(px('height')).toBeGreaterThan(16)
    wrapper.unmount()
  })

  it('stands at no miniature', async () => {
    width = 90
    const { wrapper, room } = await framed('band')
    expect(room()).toBe('')
    expect(wrapper.find<HTMLElement>('.ai-sign').element.style.visibility).toBe('hidden')
    wrapper.unmount()
  })
})
