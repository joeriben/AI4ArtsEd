/**
 * The ground rule of 2026-12-19: no model's name is shown without the card that
 * says what the model is (components/ModelNameLayer.vue).
 *
 * Held here: the name itself opens the card, wherever it stands and whoever
 * printed it -- under a chart, in a drop-down list, in a paragraph no component
 * marked --, by a resting mouse, the keyboard, a tap and a long press, and the
 * card leads to the profile.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import i18n from '@/i18n'
import ModelAxisLabel from '@/components/ModelAxisLabel.vue'
import ModelName from '@/components/ModelName.vue'
import ModelNameLayer from '@/components/ModelNameLayer.vue'
import { registerLoaded } from '@/composables/useModelRegister'
import { closeModelSteckbrief, useModelSteckbrief } from '@/composables/useModelSteckbrief'

const REGISTER = {
  models: {},
  profiles: {
    roles: ['reader'],
    place_roles: {},
    families: {
      qwen: { maker: 'Alibaba', country: 'CN', modality: 'language', sources: [], variants: ['qwen3:4b', 'qwen3:8b'] },
      sd: { maker: 'Stability AI', country: 'GB', modality: 'image', sources: [], variants: ['sd15', 'sd35_large'], names: ['Stable Diffusion'] },
      gpt: { maker: 'OpenAI', country: 'US', modality: 'language', sources: [], variants: ['gpt-9', 'gpt-oss'], names: ['GPT'] },
    },
    variants: {
      sd15: { name: 'SD 1.5', year: 2022, openness: 'weights', family_id: 'sd' },
      sd35_large: { name: 'SD 3.5 Large', year: 2024, openness: 'weights', family_id: 'sd' },
      'gpt-9': { name: 'GPT-9', year: 2025, openness: 'closed', family_id: 'gpt' },
      'gpt-oss': { name: 'gpt-oss', year: 2025, openness: 'weights', family_id: 'gpt' },
      'qwen3:4b': { name: 'Qwen 3', year: 2025, openness: 'weights', params_b: 4, family_id: 'qwen' },
      'qwen3:8b': { name: 'Qwen 3', year: 2025, openness: 'weights', params_b: 8.2, family_id: 'qwen' },
    },
    aliases: { 'Qwen/Qwen3-8B': 'qwen3:8b' },
  },
}

const BOX = { left: 100, right: 200, top: 300, bottom: 316, width: 100, height: 16, x: 100, y: 300, toJSON: () => ({}) } as DOMRect

let layer: VueWrapper
const { current } = useModelSteckbrief()

function pointer(type: string, el: Element, pointerType = 'mouse', at = { x: 150, y: 308 }) {
  el.dispatchEvent(new PointerEvent(type, {
    bubbles: true, cancelable: true, pointerType, clientX: at.x, clientY: at.y,
  }))
}
const card = () => document.querySelector('.info-card')
async function rest(el: Element) {
  pointer('pointermove', el)
  vi.advanceTimersByTime(400)
  await flushPromises()
}
function onPage(html: string): HTMLElement {
  const host = document.createElement('div')
  host.className = 'page'
  host.innerHTML = html
  document.body.append(host)
  return host.firstElementChild as HTMLElement
}

beforeEach(async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: () => Promise.resolve(REGISTER) }))
  // jsdom lays nothing out: every stretch of text stands in the same box.
  Range.prototype.getClientRects = () => [BOX] as unknown as DOMRectList
  Range.prototype.getBoundingClientRect = () => BOX
  i18n.global.locale.value = 'en'
  layer = mount(ModelNameLayer, { global: { plugins: [i18n] }, attachTo: document.body })
  await registerLoaded()
  await flushPromises()
  vi.useFakeTimers()
})

afterEach(() => {
  vi.useRealTimers()
  layer.unmount()
  closeModelSteckbrief()
  document.querySelectorAll('.page').forEach(el => el.remove())
  vi.unstubAllGlobals()
})

describe('ModelNameLayer', () => {
  it("says of a whole series what it says of a model: maker, years, openness", async () => {
    await rest(onPage('<p>Stable Diffusion</p>'))
    expect(card()?.textContent).toContain('Stability AI · 2022–2024')
    expect(card()?.textContent).toContain('Open Weights')
  })

  it('names every step of openness a series holds', async () => {
    await rest(onPage('<p>GPT</p>'))
    expect(card()?.textContent).toContain('OpenAI · 2025')
    expect(card()?.textContent).toContain('Open Weights · Closed Weights')
  })

  it('opens the card at the name under a chart, and the card leads to its profile', async () => {
    const host = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
    host.classList.add('page')
    document.body.append(host)
    const label = mount(ModelAxisLabel, {
      props: { x: 0, y: 0, label: 'Qwen3 8B (04/2025)', modelKey: 'Qwen/Qwen3-8B', roleId: 'reader' },
      attachTo: host,
    })
    await rest(label.element.querySelector('tspan')!)
    expect(card()?.textContent).toContain('Alibaba · 2025')
    expect(card()?.namespaceURI).toBe('http://www.w3.org/1999/xhtml')

    card()!.querySelector('button')!.click()
    await flushPromises()
    expect(current.value).toMatchObject({ modelKey: 'Qwen/Qwen3-8B', roleId: 'reader' })
    expect(card()).toBeNull()
    label.unmount()
  })

  it('finds a name in a text nobody marked', async () => {
    await rest(onPage('<p>Qwen3 8B did not answer: timeout</p>'))
    expect(card()?.textContent).toContain('Qwen3 8B')
    expect(card()?.textContent).toContain('Alibaba · 2025')
  })

  it('opens nothing where the pointer rests beside the name', async () => {
    const p = onPage('<p>Qwen3 8B did not answer</p>')
    pointer('pointermove', p, 'mouse', { x: 400, y: 308 })
    vi.advanceTimersByTime(400)
    await flushPromises()
    expect(card()).toBeNull()
  })

  it('names the chosen model of a drop-down list', async () => {
    await rest(onPage('<select><option value="local/qwen3:8b" selected>Qwen 3 (China 2025) 8.2b</option></select>'))
    expect(card()?.textContent).toContain('Alibaba · 2025')
  })

  it('opens the profile of a generation without a size of its own', async () => {
    await rest(onPage('<p>Qwen 3 answered</p>'))
    card()!.querySelector('button')!.click()
    expect(current.value).toMatchObject({ anySize: true })
  })

  it('opens on a tap, and stays until the next touch elsewhere', async () => {
    const name = mount(ModelName, {
      props: { modelKey: 'qwen3:8b', label: 'Qwen3 8B' },
      attachTo: onPage('<div></div>'),
    })
    pointer('pointerdown', name.element, 'touch')
    pointer('pointerup', name.element, 'touch')
    name.element.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }))
    vi.advanceTimersByTime(1000)
    await flushPromises()
    expect(card()).not.toBeNull()
    // The finger reads the card; then it touches the page.
    card()!.dispatchEvent(new Event('touchstart', { bubbles: true }))
    await flushPromises()
    expect(card()).not.toBeNull()
    document.body.dispatchEvent(new Event('touchstart', { bubbles: true }))
    await flushPromises()
    expect(card()).toBeNull()
    name.unmount()
  })

  it('opens on a long press on a name inside a button, which does not press the button', async () => {
    const button = onPage('<button>Qwen3 8B</button>')
    const pressed = vi.fn()
    button.addEventListener('click', pressed)
    pointer('pointerdown', button, 'touch')
    vi.advanceTimersByTime(500)
    pointer('pointerup', button, 'touch')
    button.click()
    await flushPromises()
    expect(card()).not.toBeNull()
    expect(pressed).not.toHaveBeenCalled()
    // A tap is the button's own.
    document.body.dispatchEvent(new Event('touchstart', { bubbles: true }))
    pointer('pointerdown', button, 'touch')
    pointer('pointerup', button, 'touch')
    button.click()
    expect(pressed).toHaveBeenCalledTimes(1)
  })

  it('leaves a field that brings its own card alone', async () => {
    await rest(onPage('<button data-own-card>Qwen3 8B</button>'))
    expect(card()).toBeNull()
  })
})
