/**
 * The window of the quick guide (components/help/QuickGuideWindow.vue):
 *
 * - It lies over the page and takes no room from it.
 * - Its text is made larger, and the size is kept.
 * - It opens on the page that describes the place. The register turns to every
 *   other page; a press on an instrument goes there and the window stays open,
 *   on that instrument's page.
 * - It is no conversation: help is the mask on the page (ChatOverlay.vue).
 */
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { nextTick, reactive } from 'vue'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'

const { holder, push } = vi.hoisted(() => ({
  holder: { route: { path: '/' } as { path: string } },
  push: vi.fn(),
}))
vi.mock('vue-router', () => ({ useRoute: () => holder.route, useRouter: () => ({ push }) }))

import i18n from '@/i18n'
import QuickGuideWindow from '../QuickGuideWindow.vue'

const route = reactive({ path: '/' })
holder.route = route
let wrapper: VueWrapper | undefined

async function open(path: string) {
  route.path = path
  wrapper = mount(QuickGuideWindow, {
    attachTo: document.body,
    props: {
      modelValue: true,
      'onUpdate:modelValue': (now: boolean) => wrapper!.setProps({ modelValue: now }),
    },
    global: { plugins: [i18n] },
  })
  await flushPromises()
  await nextTick()
}

const frame = () => wrapper!.find('.guide-window')

beforeEach(() => {
  setActivePinia(createPinia())
  localStorage.clear()
  i18n.global.locale.value = 'en'
  push.mockReset()
})
afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

describe('QuickGuideWindow', () => {
  it('leaves no mark on the page it lies over', async () => {
    const before = document.documentElement.outerHTML.match(/<html[^>]*>/)![0]
    await open('/x2x-flow')
    expect(frame().exists()).toBe(true)
    expect(document.documentElement.outerHTML.match(/<html[^>]*>/)![0]).toBe(before)
    expect(document.documentElement.style.length).toBe(0)
  })

  it('holds no conversation', async () => {
    await open('/x2x-flow')
    expect(wrapper!.find('textarea').exists()).toBe(false)
  })

  it('makes the text larger and keeps the size', async () => {
    await open('/x2x-flow')
    await wrapper!.find('[aria-label="Larger text"]').trigger('click')
    expect(localStorage.getItem('help-text-scale')).toBe('1.15')
    wrapper!.unmount()
    await open('/x2x-flow')
    expect((wrapper!.find('.guide-pane').element as HTMLElement).style.getPropertyValue('zoom')
      || wrapper!.find('.guide-pane').attributes('style')).toContain('1.15')
  })

  it('opens on the page that describes the place', async () => {
    await open('/x2x-flow')
    expect(wrapper!.find('.page-head h3').text()).toBe('Flow')
    expect(wrapper!.find('.figure-button img').attributes('src')).toContain('01_flow_kurzanleitung_4k')
    expect(wrapper!.findAll('.page-steps li').length).toBeGreaterThan(2)
  })

  it('turns to every page of the guide without leaving the place', async () => {
    await open('/x2x-flow')
    expect(wrapper!.findAll('.register-tab').length).toBe(6)
    await wrapper!.findAll('.register-tab')[4]!.trigger('click')
    expect(wrapper!.findAll('.part-tab').length).toBe(7)
    await wrapper!.findAll('.part-tab')[1]!.trigger('click')
    expect(wrapper!.find('.page-head h3').text()).toBe('Cultural Knowledge & Stereotypes')
    expect(wrapper!.findAll('.instrument-row').length).toBe(8)
    expect(push).not.toHaveBeenCalled()
  })

  it('shows the instrument somebody is at above the page of its group', async () => {
    await open('/latent-lab/mean-images')
    expect(wrapper!.find('.page-here h4').text()).toBe('Mean Images')
    expect(wrapper!.find('.instrument-row.current .instrument-name').text()).toBe('Mean Images')
  })

  it('goes to an instrument and stays open on its page', async () => {
    await open('/latent-lab/mean-images')
    push.mockImplementation(async (path: string) => { route.path = path })
    await wrapper!.findAll('.instrument-name')[0]!.trigger('click')
    expect(push.mock.calls[0]![0]).toMatch(/^\/latent-lab\//)
    await flushPromises()
    await nextTick()
    expect(frame().exists()).toBe(true)
    expect(wrapper!.find('.instrument-row.current .instrument-name').text())
      .toBe(wrapper!.findAll('.instrument-name')[0]!.text())
  })

  it('closes when the visitor leaves by another way', async () => {
    await open('/x2x-flow')
    route.path = '/canvas'
    await flushPromises()
    await nextTick()
    expect(frame().exists()).toBe(false)
  })

  it.each(['ltr', 'rtl'])('starts out beside the open conversation of help (%s)', async (dir) => {
    document.documentElement.dir = dir
    // The conversation takes 400 px from the side the page is read from.
    const from = dir === 'rtl' ? window.innerWidth - 400 : 0
    const conversation = document.createElement('div')
    conversation.className = 'chat-window'
    conversation.getBoundingClientRect = () => new DOMRect(from, 80, 400, 500)
    document.body.appendChild(conversation)
    await open('/x2x-flow')
    const box = (frame().element as HTMLElement).style
    if (dir === 'rtl') expect(parseFloat(box.left) + parseFloat(box.width)).toBeLessThanOrEqual(from)
    else expect(parseFloat(box.left)).toBeGreaterThanOrEqual(400)
    conversation.remove()
    document.documentElement.removeAttribute('dir')
  })
})
