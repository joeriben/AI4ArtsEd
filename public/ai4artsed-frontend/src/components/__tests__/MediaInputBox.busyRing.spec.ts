/**
 * The ring in the head of a field that waits for a model it asked itself.
 *
 * While the page reports through `presetBusy` that the field's perspective is
 * on its way, the field shows the small turning ring it already has for a run
 * being brought in, titled with what it waits for; the preset symbol stands
 * disabled. While the field's own translation runs, the same ring stands with
 * the translation's name. The pulse of the pressed symbol is gone: no element
 * carries `translating` any more. Both forms of the field are checked: the
 * slim form (`chrome="bare"`) and the default one.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'
import MediaInputBox from '../MediaInputBox.vue'

const fetchMock = vi.fn<typeof fetch>()
let localeBefore: string

beforeEach(() => {
  setActivePinia(createPinia())
  vi.stubGlobal('fetch', fetchMock)
  localeBefore = i18n.global.locale.value
  ;(i18n.global.locale as any).value = 'en'
})

afterEach(() => {
  fetchMock.mockReset()
  vi.unstubAllGlobals()
  ;(i18n.global.locale as any).value = localeBefore
})

/** The safety route's answer, in the transport this client speaks. */
function streamed(body: unknown, status = 200): Response {
  const frames = ['event: complete\ndata: ' + JSON.stringify({ http_status: status, body }) + '\n\n']
  const encoder = new TextEncoder()
  let i = 0
  return {
    ok: true,
    status: 200,
    statusText: 'OK',
    json: () => Promise.resolve(null),
    body: {
      getReader: () => ({
        read: () =>
          i < frames.length
            ? Promise.resolve({ done: false, value: encoder.encode(frames[i++]!) })
            : Promise.resolve({ done: true, value: undefined }),
        cancel: () => Promise.resolve(),
      }),
    },
  } as unknown as Response
}

function field(chrome: 'bare' | undefined, presetBusy: boolean) {
  return mount(MediaInputBox, {
    props: {
      value: 'ein haus am see',
      inputType: 'text',
      showPresetButton: true,
      presetBusy,
      ...(chrome ? { chrome } : {}),
    },
    global: { plugins: [i18n] },
  })
}

describe.each([
  ['bare', 'bare' as const],
  ['default', undefined],
])('MediaInputBox in the %s chrome', (_name, chrome) => {
  it('shows the ring, titled with the interception, while the perspective is on its way', () => {
    const w = field(chrome, true)
    expect(w.classes('bare')).toBe(chrome === 'bare')
    const ring = w.findAll('.taking-run')
    expect(ring.length).toBe(1)
    expect(ring[0]!.attributes('role')).toBe('status')
    expect(ring[0]!.attributes('title')).toBe('Prompt Interception')
    expect(ring[0]!.attributes('aria-label')).toBe('Prompt Interception')
    expect(w.find('.preset-btn').attributes('disabled')).toBeDefined()
    expect(w.findAll('.translating').length).toBe(0)
    w.unmount()
  })

  it('shows no ring, and an enabled preset symbol, while nothing is awaited', () => {
    const w = field(chrome, false)
    expect(w.findAll('.taking-run').length).toBe(0)
    expect(w.find('.preset-btn').attributes('disabled')).toBeUndefined()
    expect(w.findAll('.translating').length).toBe(0)
    w.unmount()
  })

  it('drops the ring again when the page reports the perspective arrived', async () => {
    const w = field(chrome, true)
    expect(w.findAll('.taking-run').length).toBe(1)
    await w.setProps({ presetBusy: false })
    expect(w.findAll('.taking-run').length).toBe(0)
    expect(w.find('.preset-btn').attributes('disabled')).toBeUndefined()
    w.unmount()
  })

  it('shows the ring with the translation as title while its translation runs, and no pulse class', async () => {
    let release: (r: Response) => void = () => {}
    fetchMock
      .mockResolvedValueOnce(streamed({ safe: true, checks_passed: [] }))
      .mockImplementationOnce(() => new Promise<Response>((resolve) => (release = resolve)))
    const w = field(chrome, false)
    await w.find('.translate-btn').trigger('click')
    await vi.waitFor(() => expect(w.findAll('.taking-run').length).toBe(1))
    const ring = w.find('.taking-run')
    expect(ring.attributes('role')).toBe('status')
    expect(ring.attributes('title')).toBe('Translation into English')
    expect(w.find('.translate-btn').attributes('disabled')).toBeDefined()
    expect(w.findAll('.translating').length).toBe(0)
    release(streamed({ status: 'success', translated_text: 'a house by the lake' }))
    await vi.waitFor(() => expect(w.findAll('.taking-run').length).toBe(0))
    await flushPromises()
    w.unmount()
  })
})
