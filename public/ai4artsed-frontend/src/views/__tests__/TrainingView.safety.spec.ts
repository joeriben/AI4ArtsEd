/**
 * The training page and the platform's checks.
 *
 * A handful of images the intake refuses leaves the set, and the block goes to
 * the safety window; what was staged before stays. A description the check at
 * the result withheld says so in its field. A start the intake refuses says
 * the platform's sentence for the block in the protocol, and reports the block.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'

const http = vi.hoisted(() => ({ post: vi.fn(), clientGet: vi.fn(), get: vi.fn() }))
vi.mock('axios', () => ({
  default: {
    create: () => ({
      post: http.post, get: http.clientGet,
      interceptors: { request: { use: vi.fn() }, response: { use: vi.fn() } },
    }),
    get: http.get,
    post: vi.fn(),
  },
}))

import TrainingView from '../TrainingView.vue'
import ShellRun from '@/components/ShellRun.vue'
import { useSafetyEventStore } from '@/stores/safetyEvent'

const t = (key: string, named: Record<string, unknown> = {}) => i18n.global.t(key, named)

function picture(name: string): File {
  return new File([new Uint8Array([1, 2, 3])], name, { type: 'image/png' })
}

function item(file: string, caption: string | null, withheld = false) {
  return { file, caption, failed: false, withheld }
}

function refusal(block: Record<string, string>) {
  return Object.assign(new Error('Request failed with status code 403'), {
    response: { status: 403, data: { error: 'safety_blocked', safety_block: block } },
  })
}

let wrapper: VueWrapper | null = null

function mountView(): VueWrapper {
  const pinia = createPinia()
  setActivePinia(pinia)
  wrapper = mount(TrainingView, {
    global: { plugins: [i18n, pinia], stubs: { ShellRun: true, ColumnFold: true } },
  })
  return wrapper
}

/** Add files through the hidden input, as a click on the drop zone does. */
async function add(view: VueWrapper, files: File[]) {
  const input = view.find('input[type="file"]')
  Object.defineProperty(input.element, 'files', { value: files, configurable: true })
  await input.trigger('change')
  await flushPromises()
}

beforeEach(() => {
  http.post.mockReset()
  http.clientGet.mockReset()
  http.get.mockReset()
  http.get.mockResolvedValue({ data: {} })
  vi.stubGlobal('fetch', vi.fn(() => Promise.resolve({ json: () => Promise.resolve({}) })))
  Object.assign(URL, { createObjectURL: vi.fn(() => 'blob:picture'), revokeObjectURL: vi.fn() })
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = null
  vi.unstubAllGlobals()
})

describe('the training page and the checks', () => {
  it('lets a handful the intake refused leave the set and reports the block', async () => {
    const view = mountView()
    const block = { checkpoint: 'intake', reason_key: 'image_content', reason: '', field: 'images[1]' }
    http.post.mockRejectedValueOnce(refusal(block))
    await add(view, [picture('a.png'), picture('b.png')])

    expect(view.find('.drop-zone').text()).toBe(t('training.labels.dropZone'))
    expect(view.findAll('.caption-card')).toHaveLength(0)
    expect(URL.revokeObjectURL).toHaveBeenCalledTimes(2)
    expect(useSafetyEventStore().pendingBlock?.block).toEqual(block)
    expect(useSafetyEventStore().pendingBlock?.operational).toBe(false)
  })

  it('keeps what was staged before when a later handful is refused', async () => {
    const view = mountView()
    const staged = [item('001.png', 'a red door')]
    http.post.mockResolvedValueOnce({ data: { token: 't1', running: false, items: staged } })
    http.get.mockResolvedValue({ data: { running: false, items: staged } })
    await add(view, [picture('a.png')])

    http.post.mockRejectedValueOnce(
      refusal({ checkpoint: 'intake', reason_key: 'image_content', reason: '', field: 'images[0]' }))
    await add(view, [picture('b.png')])

    expect((http.post.mock.calls[1]![1] as FormData).get('token')).toBe('t1')
    expect(view.findAll('.caption-card')).toHaveLength(1)
    expect((view.find('textarea').element as HTMLTextAreaElement).value).toBe('a red door')
    expect(view.find('.drop-zone').text()).toBe(t('training.labels.imagesSelected', { count: 1 }))
  })

  it('says in its field that the check withheld a description', async () => {
    const view = mountView()
    http.post.mockResolvedValueOnce({ data: { token: 't1', running: true, items: [item('001.png', null)] } })
    http.get.mockResolvedValue({ data: { running: false, items: [item('001.png', null, true)] } })
    await add(view, [picture('a.png')])

    const field = () => view.find('textarea')
    expect((field().element as HTMLTextAreaElement).placeholder).toBe(t('training.captions.waiting'))
    await new Promise((resolve) => setTimeout(resolve, 1700))
    await flushPromises()
    expect((field().element as HTMLTextAreaElement).placeholder).toBe(t('training.captions.withheld'))
    expect(field().classes()).not.toContain('caption-pending')
  })

  it('says a start the intake refused in the protocol and reports the block', async () => {
    const view = mountView()
    const items = ['001', '002', '003', '004', '005'].map((n) => item(`${n}.png`, 'a door'))
    http.post.mockResolvedValueOnce({ data: { token: 't1', running: false, items } })
    http.get.mockResolvedValue({ data: { running: false, items } })
    await add(view, ['a', 'b', 'c', 'd', 'e'].map((n) => picture(`${n}.png`)))
    await view.find('input.setting-input').setValue('Lisa Muster')

    const block = { checkpoint: 'intake', reason_key: 'personal_data', reason: '', field: 'project_name' }
    http.clientGet.mockResolvedValueOnce({ data: { can_train: true, card_sufficient: true, total_gb: 96, used_gb: 0,
      free_gb: 96, usage_percent: 0, min_required_gb: 35, recommendation: null } })
    http.post.mockRejectedValueOnce(refusal(block))
    view.findComponent(ShellRun).vm.$emit('run')
    await flushPromises()
    await view.find('.proceed-btn').trigger('click')
    await flushPromises()

    const calls = http.post.mock.calls
    expect(calls[calls.length - 1]![0]).toBe('/api/training/start')
    const lines = view.findAll('.log-line').map((line) => line.text())
    expect(lines[lines.length - 1]).toBe(`Error: ${t('safetyBlocked.dsgvo')}`)
    expect(useSafetyEventStore().pendingBlock?.block).toEqual(block)
  })
})

// ---------------------------------------------------------------------------
// The VRAM check and its three cases (UCD-645). The check asks for the mode
// the card runs in: enough free memory starts, a big enough card whose
// memory other models hold offers the unloading, and a card too small to
// hold the run names itself and offers nothing.
// ---------------------------------------------------------------------------
describe('the VRAM check and its three cases', () => {
  const occupied = { total_gb: 31.8, used_gb: 25.5, free_gb: 6.3, usage_percent: 80,
    can_train: false, card_sufficient: true, min_required_gb: 22, recommendation: null }
  const tooSmall = { total_gb: 16, used_gb: 4, free_gb: 12, usage_percent: 25,
    can_train: false, card_sufficient: false, min_required_gb: 22, recommendation: null }
  const enough = { total_gb: 31.8, used_gb: 7.5, free_gb: 24.3, usage_percent: 24,
    can_train: true, card_sufficient: true, min_required_gb: 22, recommendation: null }

  const openDialog = async (payload: Record<string, unknown>) => {
    const view = mountView()
    const items = ['001', '002', '003', '004', '005'].map((n) => item(`${n}.png`, 'a door'))
    http.post.mockResolvedValueOnce({ data: { token: 't1', running: false, items } })
    http.get.mockResolvedValue({ data: { running: false, items } })
    await add(view, ['a', 'b', 'c', 'd', 'e'].map((n) => picture(`${n}.png`)))
    await view.find('input.setting-input').setValue('Lisa Muster')
    http.clientGet.mockResolvedValueOnce({ data: JSON.parse(JSON.stringify(payload)) })
    view.findComponent(ShellRun).vm.$emit('run')
    await flushPromises()
    return view
  }

  it('starts when the card holds the run', async () => {
    const view = await openDialog(enough)
    expect(view.find('.vram-ok').text()).toBe(t('training.vram.enough'))
    expect(view.find('.clear-btn').exists()).toBe(false)
    expect(view.find('.proceed-btn').exists()).toBe(true)
  })

  it('offers the unloading when the card is big enough but occupied', async () => {
    const view = await openDialog(occupied)
    const warning = view.find('.vram-warning').text()
    expect(warning).toContain(t('training.vram.notEnough', { gb: 22 }))
    expect(warning).toContain(t('training.vram.clearQuestion'))
    expect(view.find('.clear-btn').exists()).toBe(true)
    expect(view.find('.proceed-btn').exists()).toBe(false)
  })

  it('starts after a clear that freed enough', async () => {
    const view = await openDialog(occupied)
    http.post.mockResolvedValueOnce({ data: { success: true, results: {
      comfyui: 'Models unloaded successfully',
      llm: 'held by ComfyUI, unloaded with its models',
      new_used_gb: 2.3, new_free_gb: 29.5 } } })
    await view.find('.clear-btn').trigger('click')
    await flushPromises()

    expect(http.post.mock.calls[http.post.mock.calls.length - 1]![0]).toBe('/api/training/clear-vram')
    expect(view.find('.vram-clear-result').text()).toContain(t('training.vram.newFree'))
    expect(view.find('.vram-clear-result').text()).toContain('29.5')
    expect(view.find('.clear-btn').exists()).toBe(false)
    expect(view.find('.proceed-btn').exists()).toBe(true)
  })

  it('keeps the start away when a clear freed too little', async () => {
    const view = await openDialog(occupied)
    const all = Array.from(document.querySelectorAll('.vram-stats')).map((n) => (n as HTMLElement).textContent)
    http.post.mockResolvedValueOnce({ data: { success: true, results: {
      comfyui: 'Models unloaded successfully',
      llm: 'held by ComfyUI, unloaded with its models',
      new_used_gb: 21.5, new_free_gb: 10.3 } } })
    await view.find('.clear-btn').trigger('click')
    await flushPromises()

    // the result line reports what was freed; it does not override the check
    expect(view.find('.vram-clear-result').exists()).toBe(true)
    expect(view.find('.proceed-btn').exists()).toBe(false)
    expect(view.find('.clear-btn').exists()).toBe(true)
    expect(view.find('.vram-warning').text()).toContain(t('training.vram.notEnough', { gb: 22 }))
  })

  it('names a card too small and offers neither unloading nor start', async () => {
    const view = await openDialog(tooSmall)
    const warning = view.find('.vram-warning').text()
    expect(warning).toBe(t('training.vram.cardTooSmall', { gb: 22, total: 16 }))
    expect(warning).not.toContain(t('training.vram.clearQuestion'))
    expect(view.find('.clear-btn').exists()).toBe(false)
    expect(view.find('.proceed-btn').exists()).toBe(false)
  })
})
