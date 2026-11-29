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
import FlowRunButton from '../FlowRunButton.vue'

const TRIANGLE = 'M8 5.5 19 12 8 18.5Z'

function trianglePaths(wrapper: ReturnType<typeof mount>) {
  return wrapper.findAll('path').filter((p) => p.attributes('d') === TRIANGLE)
}

describe('FlowRunButton', () => {
  it('ready: the triangle, clickable, and no ring', async () => {
    const wrapper = mount(FlowRunButton, { props: { ready: true } })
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
    const wrapper = mount(FlowRunButton, { props: { ready: false } })
    const button = wrapper.get('button')

    expect(button.attributes('disabled')).toBeDefined()
    expect(button.attributes('aria-busy')).toBeUndefined()
    expect(trianglePaths(wrapper)).toHaveLength(1)
    expect(wrapper.find('.fl-arc').exists()).toBe(false)
  })

  it('running: the ring in place of the triangle, as a status, and the button busy', () => {
    const wrapper = mount(FlowRunButton, { props: { ready: false, running: true } })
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
    const wrapper = mount(FlowRunButton, {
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
    const wrapper = mount(FlowRunButton, { props: { ready: true, number: 1 } })

    const paths = trianglePaths(wrapper)
    expect(paths).toHaveLength(1)
    expect(paths[0]!.attributes('mask')).toMatch(/^url\(#fl-run-n-/)
    const figure = wrapper.get('mask text.play-number')
    expect(figure.text()).toBe('1')
    expect(wrapper.find('.fl-arc').exists()).toBe(false)
  })

  it('number while running: the figure stands still in the middle of the ring', () => {
    const wrapper = mount(FlowRunButton, { props: { ready: false, running: true, number: 1 } })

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
