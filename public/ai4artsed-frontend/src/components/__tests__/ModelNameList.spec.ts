/**
 * The open list of a drop-down that names models (components/ModelNameList.vue):
 * it stands in place of the browser's, every entry opens the model's card, and
 * the field behind it behaves as the native one does.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import i18n from '@/i18n'
import ModelNameLayer from '@/components/ModelNameLayer.vue'
import { registerLoaded } from '@/composables/useModelRegister'

const REGISTER = {
  models: {},
  profiles: {
    roles: [], place_roles: {},
    families: { qwen: { maker: 'Alibaba', country: 'CN', modality: 'language', sources: [], variants: ['qwen3:4b', 'qwen3:8b'] } },
    variants: {
      'qwen3:4b': { name: 'Qwen 3', year: 2025, openness: 'weights', params_b: 4, family_id: 'qwen' },
      'qwen3:8b': { name: 'Qwen 3', year: 2025, openness: 'weights', params_b: 8.2, family_id: 'qwen' },
    },
    aliases: {},
  },
}
const MODELS = `<select>
  <option value="" disabled>choose</option>
  <optgroup label="Local"><option value="qwen3:4b" selected>Qwen 3 4b</option><option value="qwen3:8b">Qwen 3 8b</option></optgroup>
  <option value="other">Other</option></select>`
const BOX = { left: 10, right: 110, top: 100, bottom: 120, width: 100, height: 20, x: 10, y: 100, toJSON: () => ({}) } as DOMRect

let layer: VueWrapper
const list = () => document.querySelector<HTMLElement>('.model-name-list')
const entries = () => [...document.querySelectorAll<HTMLElement>('.mnl-option')]

function onPage<T extends HTMLElement>(html: string, selector: string): T {
  const host = document.createElement('div')
  host.className = 'page'
  host.innerHTML = html
  document.body.append(host)
  return host.querySelector<T>(selector)!
}
async function press(el: Element) {
  const event = new MouseEvent('mousedown', { bubbles: true, cancelable: true, button: 0 })
  el.dispatchEvent(event)
  await flushPromises()
  return event
}
async function key(el: Element, name: string) {
  const event = new KeyboardEvent('keydown', { key: name, bubbles: true, cancelable: true })
  el.dispatchEvent(event)
  await flushPromises()
  return event
}

beforeEach(async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: () => Promise.resolve(REGISTER) }))
  Range.prototype.getClientRects = () => [BOX] as unknown as DOMRectList
  Range.prototype.getBoundingClientRect = () => BOX
  layer = mount(ModelNameLayer, { global: { plugins: [i18n] }, attachTo: document.body })
  await registerLoaded()
  await flushPromises()
})
afterEach(() => {
  vi.useRealTimers()
  layer.unmount()
  document.querySelectorAll('.page').forEach(el => el.remove())
})

describe('ModelNameList', () => {
  it('stands in place of the browser list, entry by entry', async () => {
    const select = onPage<HTMLSelectElement>(MODELS, 'select')
    expect((await press(select)).defaultPrevented).toBe(true)
    expect(entries().map(e => e.textContent)).toEqual(['choose', 'Qwen 3 4b', 'Qwen 3 8b', 'Other'])
    expect(list()!.querySelector('.mnl-group')!.textContent).toBe('Local')
    expect(entries()[1]!.classList.contains('chosen')).toBe(true)
    await press(select)
    expect(list()).toBeNull()
  })

  it('leaves a list that names no model to the browser', async () => {
    const select = onPage<HTMLSelectElement>('<select><option>short</option><option>long</option></select>', 'select')
    expect((await press(select)).defaultPrevented).toBe(false)
    expect(list()).toBeNull()
  })

  it('opens the card of every entry under a resting pointer', async () => {
    await press(onPage<HTMLSelectElement>(MODELS, 'select'))
    vi.useFakeTimers()
    for (const [i, size] of [[1, '4b'], [2, '8b']] as const) {
      entries()[i]!.dispatchEvent(new PointerEvent('pointermove', { bubbles: true, pointerType: 'mouse', clientX: 50, clientY: 110 }))
      vi.advanceTimersByTime(400)
      await flushPromises()
      expect(document.querySelector('.info-card')?.textContent).toContain(`Qwen 3 ${size}`)
      expect(document.querySelector('.info-card')?.textContent).toContain('Alibaba')
    }
  })

  it('chooses as the native list does: the value, and one change', async () => {
    const select = onPage<HTMLSelectElement>(MODELS, 'select')
    const changed = vi.fn()
    select.addEventListener('change', changed)
    await press(select)
    entries()[0]!.click()
    expect(changed).not.toHaveBeenCalled()
    entries()[2]!.click()
    await flushPromises()
    expect(select.value).toBe('qwen3:8b')
    expect(changed).toHaveBeenCalledTimes(1)
    expect(list()).toBeNull()
  })

  it('follows the keyboard, and keeps the keys from the page behind it', async () => {
    const select = onPage<HTMLSelectElement>(MODELS, 'select')
    const behind = vi.fn()
    document.addEventListener('keydown', behind)
    await key(select, 'ArrowDown')
    expect(list()).not.toBeNull()
    await key(select, 'ArrowDown')
    expect(entries()[2]!.classList.contains('active')).toBe(true)
    await key(select, 'o')
    expect(entries()[3]!.classList.contains('active')).toBe(true)
    await key(select, 'ArrowUp')
    await key(select, 'Enter')
    expect(select.value).toBe('qwen3:8b')
    await key(select, ' ')
    await key(select, 'Escape')
    expect(list()).toBeNull()
    expect(behind).not.toHaveBeenCalled()
    document.removeEventListener('keydown', behind)
  })

  it('takes over the list of a text field', async () => {
    const input = onPage<HTMLInputElement>(
      '<input list="m"><datalist id="m"><option value="qwen3:4b">Qwen 3 (4b)</option><option value="qwen3:8b">Qwen 3 (8b)</option></datalist>', 'input')
    // The first press opens it; the focus follows the press.
    await press(input)
    expect(input.hasAttribute('list')).toBe(false)
    expect(entries().map(e => e.textContent)).toEqual(['Qwen 3 (4b)', 'Qwen 3 (8b)'])
    const written = vi.fn()
    input.addEventListener('input', written)
    entries()[1]!.click()
    expect(input.value).toBe('qwen3:8b')
    expect(written).toHaveBeenCalledTimes(1)
  })

  it('stands on the entry of the provider the field names, where two carry one path', async () => {
    const input = onPage<HTMLInputElement>(
      '<input list="m" value="qwen3:4b" data-provider="b"><datalist id="m"><option value="qwen3:4b" data-provider="a">Qwen 3 (a)</option><option value="qwen3:4b" data-provider="b">Qwen 3 (b)</option></datalist>', 'input')
    await press(input)
    expect(entries().map(e => e.classList.contains('active'))).toEqual([false, true])
  })

  it('narrows by the words typed, keeps the reasoning level, and says which entry was taken', async () => {
    const input = onPage<HTMLInputElement>(
      '<input list="m"><datalist id="m"><option value="qwen3:4b">Qwen 3 (4b)</option><option value="qwen3:8b">Qwen 3 (8b)</option><option value="x/medium-3">x/medium-3</option></datalist>', 'input')
    const options = [...document.querySelectorAll('#m option')]
    const shown = async (text: string) => {
      input.value = text
      input.dispatchEvent(new InputEvent('input', { bubbles: true }))
      await flushPromises()
      return entries().map(e => e.textContent)
    }
    input.dispatchEvent(new FocusEvent('focusin', { bubbles: true }))
    input.focus()
    const taken = vi.fn()
    input.addEventListener('input', event => {
      if (event instanceof CustomEvent) taken(event.detail.option)
    })

    expect(await shown('8b qwen')).toEqual(['Qwen 3 (8b)'])
    expect(await shown('nothing')).toEqual([])
    expect(await shown('qwen3:4 xhigh')).toEqual(['Qwen 3 (4b)'])
    entries()[0]!.click()
    expect(input.value).toBe('qwen3:4b xhigh')
    expect(taken).toHaveBeenLastCalledWith(options[0])
    // The level stays with another model.
    await press(input)
    entries()[1]!.click()
    expect(input.value).toBe('qwen3:8b xhigh')
    // 'medium' is a level, and here a word of the name.
    expect(await shown('x medium')).toEqual(['x/medium-3'])
    entries()[0]!.click()
    expect(input.value).toBe('x/medium-3')
  })
})
