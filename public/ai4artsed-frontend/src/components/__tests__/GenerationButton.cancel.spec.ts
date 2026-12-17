/**
 * GenerationButton can stop the run it started (UCD-771, 2026-12-14).
 *
 * Held here: with `cancellable`, a button whose run is executing stays
 * pressable, carries the localized stop word, and answers a press with
 * `cancel`, never with a second `click`; while `stopping` it swallows presses.
 * Without `cancellable` an executing button stays the inert one it was, and
 * the device-busy press still cancels as before.
 */
import { describe, it, expect, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import i18n from '@/i18n'
import GenerationButton from '../GenerationButton.vue'

beforeEach(() => {
  i18n.global.locale.value = 'en'
})

function mountButton(props: Record<string, unknown>) {
  return mount(GenerationButton, { props: { label: 'Send', ...props }, global: { plugins: [i18n] } })
}

describe('GenerationButton - the stop at the trigger', () => {
  it('idle: a press starts the run', async () => {
    const w = mountButton({})
    await w.get('button').trigger('click')
    expect(w.emitted('click')).toEqual([[]])
    expect(w.emitted('cancel')).toBeUndefined()
  })

  it('executing without cancellable stays inert', async () => {
    const w = mountButton({ executing: true, executingLabel: 'Sending' })
    const button = w.get('button')
    expect(button.attributes('disabled')).toBeDefined()
    expect(button.text()).toContain('Sending')
    await button.trigger('click')
    expect(w.emitted('click')).toBeUndefined()
    expect(w.emitted('cancel')).toBeUndefined()
  })

  it('executing and cancellable: pressable, says Stop, and a press is cancel and never click', async () => {
    const w = mountButton({ executing: true, executingLabel: 'Sending', cancellable: true })
    const button = w.get('button')
    expect(button.attributes('disabled')).toBeUndefined()
    expect(button.classes()).toContain('cancellable')
    expect(button.text()).toContain(i18n.global.t('common.stop'))
    await button.trigger('click')
    expect(w.emitted('cancel')).toEqual([[]])
    expect(w.emitted('click')).toBeUndefined()
  })

  it('stopping: says so, is aria-disabled and swallows presses', async () => {
    const w = mountButton({ executing: true, cancellable: true, stopping: true })
    const button = w.get('button')
    expect(button.attributes('aria-disabled')).toBe('true')
    expect(button.text()).toContain(i18n.global.t('common.stopping'))
    await button.trigger('click')
    expect(w.emitted('cancel')).toBeUndefined()
    expect(w.emitted('click')).toBeUndefined()
  })

  it('cancellable has no effect while nothing executes', async () => {
    const w = mountButton({ cancellable: true })
    const button = w.get('button')
    expect(button.classes()).not.toContain('cancellable')
    expect(button.text()).toContain('Send')
    await button.trigger('click')
    expect(w.emitted('click')).toEqual([[]])
    expect(w.emitted('cancel')).toBeUndefined()
  })

  it('device busy: a press still cancels the previous generation', async () => {
    const w = mountButton({ deviceBusy: true })
    const button = w.get('button')
    expect(button.text()).toContain(i18n.global.t('mediaInput.cancelPrevious'))
    await button.trigger('click')
    expect(w.emitted('cancel')).toEqual([[]])
    expect(w.emitted('click')).toBeUndefined()
  })
})
