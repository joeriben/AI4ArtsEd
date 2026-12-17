/**
 * The bar's trigger is also the way out of its run (UCD-771, 2026-12-14).
 *
 * ShellRun passes `cancellable` and `stopping` on to the triangle and answers
 * a press on a running triangle with `cancel` — with the step's index where
 * the surface runs numbered steps — and never with a second `run`.
 */
import { describe, it, expect } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import i18n from '@/i18n'
import ShellRun from '../ShellRun.vue'

async function mountRun(props: Record<string, unknown>) {
  // No shell around it: the Teleport is switched off and the trigger stands
  // where the surface put the component. The bar is claimed on mount, so the
  // trigger appears one tick later.
  const w = mount(ShellRun, { props, global: { plugins: [i18n], provide: { shellFrame: false } } })
  await flushPromises()
  return w
}

describe('ShellRun - the stop at the trigger', () => {
  it('idle: one triangle, a press is a run', async () => {
    const w = await mountRun({ ready: true })
    await w.get('button.fl-run').trigger('click')
    expect(w.emitted('run')).toEqual([[]])
    expect(w.emitted('cancel')).toBeUndefined()
  })

  it('running and cancellable: the press is the stop, never a second run', async () => {
    const w = await mountRun({ ready: false, running: true, cancellable: true, label: 'Answer', count: 3, total: 12 })
    const button = w.get('button.fl-run')
    expect(button.attributes('disabled')).toBeUndefined()
    expect(button.find('rect.fl-stop').exists()).toBe(true)
    await button.trigger('click')
    expect(w.emitted('cancel')).toEqual([[]])
    expect(w.emitted('run')).toBeUndefined()
    // The readout of the run still stands beside it.
    expect(w.text()).toContain('3')
  })

  it('stopping: the trigger takes no press while the run is taken down', async () => {
    const w = await mountRun({ running: true, cancellable: true, stopping: true })
    const button = w.get('button.fl-run')
    expect(button.attributes('aria-disabled')).toBe('true')
    await button.trigger('click')
    expect(w.emitted('cancel')).toBeUndefined()
    expect(w.emitted('run')).toBeUndefined()
  })

  it('running without cancellable stays the inert ring it was', async () => {
    const w = await mountRun({ running: true })
    const button = w.get('button.fl-run')
    expect(button.attributes('disabled')).toBeDefined()
    expect(button.find('rect.fl-stop').exists()).toBe(false)
  })

  it('steps: the running step stops itself and names its index', async () => {
    const w = await mountRun({
      steps: [
        { ready: false, running: true, cancellable: true },
        { ready: false },
      ],
      running: true,
    })
    const [first, second] = w.findAll('button.fl-run')
    expect(first!.find('rect.fl-stop').exists()).toBe(true)
    expect(second!.attributes('disabled')).toBeDefined()
    await first!.trigger('click')
    expect(w.emitted('cancel')).toEqual([[0]])
    expect(w.emitted('run')).toBeUndefined()
  })
})
