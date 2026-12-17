/**
 * The stop of one run (composables/useRunCancel.ts, UCD-771).
 */
import { describe, it, expect } from 'vitest'
import { defineComponent, h } from 'vue'
import { mount } from '@vue/test-utils'
import { useRunCancel, type RunCancel } from '../useRunCancel'

function host(opts?: { stopOnUnmount?: boolean }) {
  let api!: RunCancel
  const C = defineComponent({
    setup() {
      api = useRunCancel(opts)
      return () => h('div')
    },
  })
  const wrapper = mount(C)
  return { wrapper, api: () => api }
}

describe('useRunCancel', () => {
  it('begin hands out a live signal; cancel aborts it and says the stop is on its way', () => {
    const { api } = host()
    const signal = api().begin()
    expect(signal.aborted).toBe(false)
    expect(api().stopping.value).toBe(false)
    expect(api().cancel()).toBe(true)
    expect(signal.aborted).toBe(true)
    expect(api().stopping.value).toBe(true)
    expect(api().stopped(signal)).toBe(true)
  })

  it('a second press while stopping does nothing more', () => {
    const { api } = host()
    api().begin()
    expect(api().cancel()).toBe(true)
    expect(api().cancel()).toBe(false)
  })

  it('settle with the run that ended clears the stop; a stale run clears nothing', () => {
    const { api } = host()
    const first = api().begin()
    api().cancel()
    const second = api().begin()
    expect(first.aborted).toBe(true)
    expect(api().stopping.value).toBe(false)
    api().cancel()
    api().settle(first)
    expect(api().stopping.value).toBe(true)
    api().settle(second)
    expect(api().stopping.value).toBe(false)
    expect(api().signal()).toBeUndefined()
  })

  it('a new run stops a run that is somehow still out', () => {
    const { api } = host()
    const first = api().begin()
    api().begin()
    expect(first.aborted).toBe(true)
  })

  it('cancel with nothing out is nothing', () => {
    const { api } = host()
    expect(api().cancel()).toBe(false)
    expect(api().stopping.value).toBe(false)
  })

  it('leaving the surface stops its run', () => {
    const { wrapper, api } = host()
    const signal = api().begin()
    wrapper.unmount()
    expect(signal.aborted).toBe(true)
  })

  it('a surface whose run outlives it can keep it', () => {
    const { wrapper, api } = host({ stopOnUnmount: false })
    const signal = api().begin()
    wrapper.unmount()
    expect(signal.aborted).toBe(false)
  })
})
