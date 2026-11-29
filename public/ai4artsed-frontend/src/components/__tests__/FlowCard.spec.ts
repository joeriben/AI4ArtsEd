/**
 * What a press on a card does to the card.
 *
 * A card turns by HOLDING, in both directions, and a click turns it in neither.
 * The back of a turned card carries buttons (keep, save), and the front of a
 * sound or a film carries its player. A click on one of them belongs to that
 * control: it must not turn the card, and a click that only starts a press on
 * a player must not look like the start of a hold.
 */
import { afterEach, describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { defineComponent, h } from 'vue'
import FlowCard from '../FlowCard.vue'

/**
 * A button that redraws its own content in its own click handler, as the star
 * does when it swaps its outline for the filled one. The drawing it was clicked
 * on has left the page by the time the click reaches the face behind it.
 */
const Star = defineComponent({
  setup() {
    return () =>
      h(
        'button',
        {
          class: 'star',
          onClick: (ev: MouseEvent) => {
            const button = ev.currentTarget as HTMLElement
            button.replaceChildren(document.createElement('i'))
          },
        },
        [h('span', { class: 'drawing' })]
      )
  },
})

function card() {
  return mount(FlowCard, {
    attachTo: document.body,
    slots: {
      default: () => [h('div', { class: 'plain' }, 'front'), h('audio', { class: 'player' })],
      back: () => [h(Star), h('p', { class: 'text' }, 'record')],
    },
  })
}

const pressOn = (el: Element) =>
  el.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, isPrimary: true }))

afterEach(() => {
  vi.useRealTimers()
})

async function turn(wrapper: ReturnType<typeof card>) {
  await wrapper.find('.face').trigger('keydown.enter')
  expect(wrapper.classes()).toContain('flipped')
}

describe('the turned side of a card', () => {
  it('stays turned when a button on it redraws itself in its click', async () => {
    const wrapper = card()
    await turn(wrapper)

    await wrapper.find('.drawing').trigger('click')

    expect(wrapper.classes()).toContain('flipped')
    wrapper.unmount()
  })

  it('does not turn back on a click on its plain text', async () => {
    const wrapper = card()
    await turn(wrapper)

    await wrapper.find('.text').trigger('click')

    expect(wrapper.classes()).toContain('flipped')
    wrapper.unmount()
  })

  it('turns back when its plain text is held for 450 ms', async () => {
    vi.useFakeTimers()
    const wrapper = card()
    await turn(wrapper)

    pressOn(wrapper.find('.text').element)
    await vi.advanceTimersByTimeAsync(449)
    expect(wrapper.classes()).toContain('flipped')
    await vi.advanceTimersByTimeAsync(2)

    expect(wrapper.classes()).not.toContain('flipped')
    wrapper.unmount()
  })

  it('turns back only once the hold is out, and a release before that leaves it turned', async () => {
    vi.useFakeTimers()
    const wrapper = card()
    await turn(wrapper)

    pressOn(wrapper.find('.text').element)
    await vi.advanceTimersByTimeAsync(200)
    window.dispatchEvent(new PointerEvent('pointerup'))
    await vi.advanceTimersByTimeAsync(600)

    expect(wrapper.classes()).toContain('flipped')
    wrapper.unmount()
  })

  it('draws the ring of the hold on its own face', async () => {
    vi.useFakeTimers()
    const wrapper = card()
    await turn(wrapper)

    pressOn(wrapper.find('.text').element)
    await wrapper.vm.$nextTick()

    expect(wrapper.find('.face.back').classes()).toContain('hold-progress')

    window.dispatchEvent(new PointerEvent('pointerup'))
    wrapper.unmount()
  })

  it('starts no hold on a button on it', async () => {
    vi.useFakeTimers()
    const wrapper = card()
    await turn(wrapper)

    pressOn(wrapper.find('.drawing').element)
    await vi.advanceTimersByTimeAsync(600)

    expect(wrapper.classes()).toContain('flipped')
    expect(wrapper.find('.face.back').classes()).not.toContain('hold-progress')
    wrapper.unmount()
  })
})

describe('the ring of a hold', () => {
  const press = (el: Element) =>
    el.dispatchEvent(
      new PointerEvent('pointerdown', { bubbles: true, button: 0, isPrimary: true })
    )

  it('runs at once on the picture of a card', async () => {
    const wrapper = card()

    press(wrapper.find('.plain').element)
    await wrapper.vm.$nextTick()

    const face = wrapper.find('.face')
    expect(face.classes()).toContain('hold-progress')
    expect(face.classes()).not.toContain('hold-late')

    window.dispatchEvent(new PointerEvent('pointerup'))
    wrapper.unmount()
  })

  it('comes in late on a player, whose play button is pressed as a click', async () => {
    const wrapper = card()

    press(wrapper.find('.player').element)
    await wrapper.vm.$nextTick()

    const face = wrapper.find('.face')
    expect(face.classes()).toContain('hold-progress')
    expect(face.classes()).toContain('hold-late')

    window.dispatchEvent(new PointerEvent('pointerup'))
    wrapper.unmount()
  })
})
