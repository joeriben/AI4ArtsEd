/**
 * A frame that opens over another lies over it, whatever order the two hang in
 * `body` in (components/OverlayFrame.vue, 2026-12-16): the model profile has its
 * place there from the start of the app, and the 3D window of the flow, which
 * names a model, comes later.
 */
import { describe, it, expect } from 'vitest'
import { defineComponent, h, ref, nextTick } from 'vue'
import { mount } from '@vue/test-utils'
import i18n from '@/i18n'
import OverlayFrame from '../OverlayFrame.vue'

describe('OverlayFrame: what lies on top', () => {
  it('is the frame opened last', async () => {
    const [profile, editor] = [ref(false), ref(false)]
    const Host = defineComponent(() => () => [
      h(OverlayFrame, { modelValue: profile.value, title: 'Profile' }),
      editor.value ? h(OverlayFrame, { modelValue: true, title: 'Editor' }) : null,
    ])
    const wrapper = mount(Host, { attachTo: document.body, global: { plugins: [i18n], stubs: { transition: true } } })
    const layerOf = (title: string) => {
      const frame = [...document.querySelectorAll<HTMLElement>('.modal-overlay')]
        .find((one) => one.querySelector('h1')?.textContent === title)
      return Number(frame?.style.zIndex || 2000)
    }
    editor.value = true
    await nextTick()
    expect(layerOf('Editor')).toBe(2000)
    profile.value = true
    await nextTick()
    expect(layerOf('Profile')).toBeGreaterThan(layerOf('Editor'))
    profile.value = false
    await nextTick()
    profile.value = true
    await nextTick()
    expect(layerOf('Profile')).toBe(2001)
    wrapper.unmount()
  })

  it('is closed by Escape alone, and the frame under it by the next press', async () => {
    const [profile, editor] = [ref(false), ref(false)]
    const Host = defineComponent(() => () => [
      h(OverlayFrame, { modelValue: profile.value, title: 'Profile', 'onUpdate:modelValue': () => { profile.value = false } }),
      h(OverlayFrame, { modelValue: editor.value, title: 'Editor', 'onUpdate:modelValue': () => { editor.value = false } }),
    ])
    const wrapper = mount(Host, { attachTo: document.body, global: { plugins: [i18n], stubs: { transition: true } } })
    editor.value = true
    await nextTick()
    profile.value = true
    await nextTick()
    // A browser updates the page between two listeners of one press; a press
    // from a script does not, so the same one is sent again after the update.
    const press = new KeyboardEvent('keydown', { key: 'Escape' })
    document.dispatchEvent(press)
    await nextTick()
    document.dispatchEvent(press)
    await nextTick()
    expect([profile.value, editor.value]).toEqual([false, true])
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await nextTick()
    expect(editor.value).toBe(false)
    wrapper.unmount()
  })
})
