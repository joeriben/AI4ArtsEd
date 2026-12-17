/**
 * The run trigger in its three states, and the waiting ring that takes the
 * triangle's place while a run is out (UCD-503, 2026-11-24).
 *
 * The ring is drawn IN the same 24-unit svg `.play` that holds the triangle, so
 * the sizes given to `.play` hold it without a jump. A run that is out shows no
 * triangle at all, and there is no second element in the trigger's corner.
 */
import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import i18n from '@/i18n'
import FlowRunButton from '../FlowRunButton.vue'

const TRIANGLE = 'M8 5.5 19 12 8 18.5Z'

function trianglePaths(wrapper: ReturnType<typeof mount>) {
  return wrapper.findAll('path').filter((p) => p.attributes('d') === TRIANGLE)
}

describe('FlowRunButton', () => {
  it('ready: the triangle, clickable, and no ring', async () => {
    const wrapper = mount(FlowRunButton, { global: { plugins: [i18n] }, props: { ready: true } })
    const button = wrapper.get('button')
    const svg = wrapper.get('svg.play')

    expect(button.attributes('disabled')).toBeUndefined()
    expect(button.attributes('aria-busy')).toBeUndefined()
    expect(trianglePaths(wrapper)).toHaveLength(1)
    expect(wrapper.find('.fl-arc').exists()).toBe(false)
    expect(wrapper.find('circle').exists()).toBe(false)
    expect(svg.attributes('aria-hidden')).toBe('true')
    expect(svg.attributes('role')).toBeUndefined()

    await button.trigger('click')
    expect(wrapper.emitted('click')).toHaveLength(1)
  })

  it('not ready: the triangle, disabled, and no ring', () => {
    const wrapper = mount(FlowRunButton, { global: { plugins: [i18n] }, props: { ready: false } })
    const button = wrapper.get('button')

    expect(button.attributes('disabled')).toBeDefined()
    expect(button.attributes('aria-busy')).toBeUndefined()
    expect(trianglePaths(wrapper)).toHaveLength(1)
    expect(wrapper.find('.fl-arc').exists()).toBe(false)
  })

  it('running: the ring in place of the triangle, as a status, and the button busy', () => {
    const wrapper = mount(FlowRunButton, { global: { plugins: [i18n] }, props: { ready: false, running: true } })
    const button = wrapper.get('button')
    const svgs = wrapper.findAll('svg')

    expect(svgs).toHaveLength(1)
    const svg = svgs[0]!
    expect(svg.classes()).toContain('play')
    expect(svg.attributes('viewBox')).toBe('0 0 24 24')
    expect(svg.attributes('role')).toBe('status')
    expect(svg.attributes('aria-hidden')).toBeUndefined()
    expect(button.attributes('aria-busy')).toBe('true')
    expect(button.classes()).toContain('running')

    const circles = svg.findAll('circle')
    expect(circles).toHaveLength(2)
    for (const c of circles) {
      expect(c.attributes('cx')).toBe('12')
      expect(c.attributes('cy')).toBe('12')
      expect(c.attributes('r')).toBe('7.5')
      expect(c.attributes('stroke')).toBe('currentColor')
    }
    const arc = svg.get('.fl-arc')
    expect(arc.attributes('stroke-dasharray')).toBe('12 36')
    expect(arc.attributes('stroke-linecap')).toBe('round')
    expect(circles.filter((c) => c.attributes('stroke-opacity') === '0.2')).toHaveLength(1)

    expect(trianglePaths(wrapper)).toHaveLength(0)
    expect(wrapper.find('path').exists()).toBe(false)
    expect(wrapper.find('.fl-wait').exists()).toBe(false)
    expect(wrapper.find('text').exists()).toBe(false)
  })

  it('labelled and running: exactly one ring beside the word, no triangle', () => {
    const wrapper = mount(FlowRunButton, { global: { plugins: [i18n] },
      props: { ready: false, running: true, label: 'Generate voice' },
    })

    expect(wrapper.get('button').classes()).toEqual(
      expect.arrayContaining(['fl-run', 'labelled', 'running']),
    )
    expect(wrapper.findAll('svg.play')).toHaveLength(1)
    expect(wrapper.findAll('.fl-arc')).toHaveLength(1)
    expect(trianglePaths(wrapper)).toHaveLength(0)
    expect(wrapper.find('.fl-wait').exists()).toBe(false)
    expect(wrapper.get('.fl-run-label').text()).toBe('Generate voice')
  })

  it('number at rest: the figure is cut out of the triangle', () => {
    const wrapper = mount(FlowRunButton, { global: { plugins: [i18n] }, props: { ready: true, number: 1 } })

    const paths = trianglePaths(wrapper)
    expect(paths).toHaveLength(1)
    expect(paths[0]!.attributes('mask')).toMatch(/^url\(#fl-run-n-/)
    const figure = wrapper.get('mask text.play-number')
    expect(figure.text()).toBe('1')
    expect(wrapper.find('.fl-arc').exists()).toBe(false)
  })

  it('number while running: the figure stands still in the middle of the ring', () => {
    const wrapper = mount(FlowRunButton, { global: { plugins: [i18n] }, props: { ready: false, running: true, number: 1 } })

    expect(trianglePaths(wrapper)).toHaveLength(0)
    expect(wrapper.find('mask').exists()).toBe(false)
    expect(wrapper.findAll('.fl-arc')).toHaveLength(1)

    const figure = wrapper.get('svg.play > text.play-number')
    expect(figure.text()).toBe('1')
    expect(figure.attributes('x')).toBe('12')
    expect(figure.attributes('y')).toBe('12')
    expect(figure.attributes('text-anchor')).toBe('middle')
    expect(figure.attributes('fill')).toBe('currentColor')
    expect(figure.classes()).not.toContain('fl-arc')
  })
})

/**
 * The stop at the trigger (UCD-771, 2026-12-14): a running trigger that can
 * stop its run stays live, keeps the ring, carries the stop square inside it,
 * and answers a press with `cancel`, never with a second `click`.
 */
describe('FlowRunButton - the stop in place', () => {
  const opts = (props: Record<string, unknown>) => ({ global: { plugins: [i18n] }, props })

  it('running and cancellable: live, the ring kept, the square inside it, and named as the stop', async () => {
    i18n.global.locale.value = 'en'
    const wrapper = mount(FlowRunButton, opts({ ready: false, running: true, cancellable: true, title: 'Run' }))
    const button = wrapper.get('button')

    expect(button.attributes('disabled')).toBeUndefined()
    expect(button.classes()).toEqual(expect.arrayContaining(['running', 'cancellable']))
    expect(button.attributes('aria-busy')).toBe('true')
    expect(button.attributes('aria-label')).toBe('Stop')
    expect(button.attributes('title')).toBe('Stop')
    expect(button.attributes('aria-disabled')).toBeUndefined()

    // Same 24-unit svg, same ring; the square sits inside the ring's inner edge.
    const svg = wrapper.get('svg.play')
    expect(svg.attributes('viewBox')).toBe('0 0 24 24')
    expect(svg.findAll('circle')).toHaveLength(2)
    expect(svg.findAll('.fl-arc')).toHaveLength(1)
    const square = svg.get('rect.fl-stop')
    const x = Number(square.attributes('x'))
    const w = Number(square.attributes('width'))
    expect(x + w / 2).toBe(12)
    expect(Number(square.attributes('y')) + Number(square.attributes('height')) / 2).toBe(12)
    expect(Math.hypot(w / 2, w / 2)).toBeLessThan(6.5)
    expect(trianglePaths(wrapper)).toHaveLength(0)

    await button.trigger('click')
    expect(wrapper.emitted('cancel')).toHaveLength(1)
    expect(wrapper.emitted('click')).toBeUndefined()
  })

  it('running but not cancellable: dimmed and inert as before, no square', async () => {
    const wrapper = mount(FlowRunButton, opts({ ready: false, running: true }))
    const button = wrapper.get('button')
    expect(button.attributes('disabled')).toBeDefined()
    expect(wrapper.find('rect.fl-stop').exists()).toBe(false)
    expect(button.attributes('aria-label')).toBeUndefined()
    await button.trigger('click')
    expect(wrapper.emitted('cancel')).toBeUndefined()
    expect(wrapper.emitted('click')).toBeUndefined()
  })

  it('a press while running never starts a second run, even where the caller left ready on', async () => {
    const wrapper = mount(FlowRunButton, opts({ ready: true, running: true, cancellable: true }))
    await wrapper.get('button').trigger('click')
    await wrapper.get('button').trigger('click')
    expect(wrapper.emitted('click')).toBeUndefined()
    expect(wrapper.emitted('cancel')).toHaveLength(2)
  })

  it('stopping: the square dims, the button is aria-disabled, and presses are swallowed', async () => {
    i18n.global.locale.value = 'en'
    const wrapper = mount(FlowRunButton, opts({ running: true, cancellable: true, stopping: true }))
    const button = wrapper.get('button')
    // Not `disabled`: the focus stays on the button while the run is taken down.
    expect(button.attributes('disabled')).toBeUndefined()
    expect(button.attributes('aria-disabled')).toBe('true')
    expect(button.classes()).toContain('stopping')
    expect(button.attributes('aria-label')).toBe('Stopping…')
    expect(wrapper.find('rect.fl-stop').exists()).toBe(true)
    await button.trigger('click')
    expect(wrapper.emitted('cancel')).toBeUndefined()
    expect(wrapper.emitted('click')).toBeUndefined()
  })

  it('once the run has ended the trigger is the start again', async () => {
    const wrapper = mount(FlowRunButton, opts({ running: true, cancellable: true }))
    await wrapper.setProps({ running: false, ready: true })
    const button = wrapper.get('button')
    expect(button.classes()).not.toContain('cancellable')
    expect(button.attributes('aria-label')).toBeUndefined()
    expect(trianglePaths(wrapper)).toHaveLength(1)
    await button.trigger('click')
    expect(wrapper.emitted('click')).toHaveLength(1)
    expect(wrapper.emitted('cancel')).toBeUndefined()
  })

  it('keyboard: Enter and Space reach the stop through the native button', async () => {
    const wrapper = mount(FlowRunButton, opts({ running: true, cancellable: true }))
    const button = wrapper.get('button')
    expect(button.element.tagName).toBe('BUTTON')
    expect(button.attributes('type') ?? 'submit').not.toBe('reset')
    // A native button turns Enter and Space into a click; that click is the stop.
    await button.trigger('click')
    expect(wrapper.emitted('cancel')).toHaveLength(1)
  })

  it('number and cancellable: figure and square share the middle of the one ring', () => {
    const wrapper = mount(FlowRunButton, opts({ running: true, cancellable: true, number: 2 }))
    const button = wrapper.get('button')
    expect(button.classes()).toEqual(expect.arrayContaining(['numbered', 'cancellable']))
    expect(wrapper.get('svg.play > text.play-number').text()).toBe('2')
    expect(wrapper.findAll('svg.play > rect.fl-stop')).toHaveLength(1)
    expect(wrapper.findAll('.fl-arc')).toHaveLength(1)
  })

  it('labelled and cancellable: the word beside the ring is the stop', () => {
    i18n.global.locale.value = 'en'
    const wrapper = mount(FlowRunButton, opts({ running: true, cancellable: true, label: 'Generate voice' }))
    expect(wrapper.get('.fl-run-label').text()).toBe('Stop')
    expect(wrapper.get('button').attributes('disabled')).toBeUndefined()
  })

  it('the stop is said in the language of the page', () => {
    i18n.global.locale.value = 'de'
    try {
      const wrapper = mount(FlowRunButton, opts({ running: true, cancellable: true }))
      expect(wrapper.get('button').attributes('aria-label')).toBe('Stopp')
    } finally {
      i18n.global.locale.value = 'en'
    }
  })
})
