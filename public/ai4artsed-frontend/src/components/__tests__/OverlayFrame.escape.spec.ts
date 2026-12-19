/**
 * Escape closes the frame on top only (components/OverlayFrame.vue,
 * 2026-11-22): the deletion of a course opens a frame inside the layer of the
 * course leaders, and Escape there leaves the layer standing.
 */
import { describe, it, expect } from 'vitest'
import { defineComponent, h, ref, nextTick } from 'vue'
import { mount } from '@vue/test-utils'
import { createPinia } from 'pinia'
import i18n from '@/i18n'
import MediaFullscreen from '../MediaFullscreen.vue'
import OverlayFrame from '../OverlayFrame.vue'

describe('OverlayFrame: Escape', () => {
  it('closes the frame opened last and leaves the one under it', async () => {
    const outer = ref(true)
    const inner = ref(false)
    const Host = defineComponent(() => () => h(OverlayFrame, {
      modelValue: outer.value, 'onUpdate:modelValue': (v: boolean) => { outer.value = v }, size: 'full',
    }, () => h(OverlayFrame, {
      modelValue: inner.value, 'onUpdate:modelValue': (v: boolean) => { inner.value = v }, title: 'Delete',
    }, () => h('p', 'inner'))))
    const wrapper = mount(Host, { attachTo: document.body, global: { plugins: [i18n] } })
    await nextTick()
    inner.value = true
    await nextTick()
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await nextTick()
    expect(inner.value).toBe(false)
    expect(outer.value).toBe(true)
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await nextTick()
    expect(outer.value).toBe(false)
    wrapper.unmount()
  })

  it('closes a medium that stands large over the frame, and leaves the frame', async () => {
    const frame = ref(true)
    const src = ref<string | null>('/a.png')
    const Host = defineComponent(() => () => h(OverlayFrame, {
      modelValue: frame.value, 'onUpdate:modelValue': (v: boolean) => { frame.value = v }, size: 'full',
    }, () => h(MediaFullscreen, { src: src.value, onClose: () => { src.value = null } })))
    const wrapper = mount(Host, { attachTo: document.body, global: { plugins: [i18n, createPinia()] } })
    await nextTick()
    document.body.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
    await nextTick()
    expect([src.value, frame.value]).toEqual([null, true])
    wrapper.unmount()
  })
})
