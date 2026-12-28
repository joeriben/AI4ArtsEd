/**
 * The explanation of an instrument (components/InstrumentNote.vue):
 *
 * - On the instrument stands the line that opens it, and none of its text.
 * - Its text is read in the window of the quick guide, on the page of that
 *   instrument, and goes back when the window closes.
 * - The line turns a guide that is open on another page to this one.
 * - An instrument kept behind another one leaves the place to it.
 */
import { describe, it, expect, beforeEach, afterEach } from 'vitest'
import { defineComponent, h, KeepAlive, nextTick, ref } from 'vue'
import { mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'
import InstrumentNote from '../InstrumentNote.vue'
import HelpGuide from '../help/HelpGuide.vue'
import { guideFor } from '@/lib/helpPlaces'
import { useQuickGuideStore } from '@/stores/quickGuide'

const TEXT = 'Two of three models returned the same scene.'
const instrument = (name: string, text: string) => defineComponent({
  name,
  render: () => h(InstrumentNote, { label: 'Research' }, () => h('p', text)),
})
const Mean = instrument('MeanStub', TEXT)
const Other = instrument('OtherStub', 'Another text.')

const shown = ref<typeof Mean>(Mean)
let page: VueWrapper | undefined
let guide: VueWrapper | undefined

async function openGuide() {
  guide = mount(HelpGuide, {
    attachTo: document.body,
    props: { place: guideFor('/latent-lab/mean-images') },
    global: { plugins: [i18n] },
  })
  await nextTick()
  await nextTick()
}

const inGuide = () => guide!.element.querySelector('.here-note')?.textContent ?? ''

beforeEach(() => {
  setActivePinia(createPinia())
  i18n.global.locale.value = 'en'
  Element.prototype.scrollIntoView = () => {}
  shown.value = Mean
  page = mount(defineComponent({ render: () => h('div', h(KeepAlive, () => h(shown.value))) }), {
    attachTo: document.body,
    global: { plugins: [i18n] },
  })
})
afterEach(() => {
  guide?.unmount()
  page?.unmount()
  guide = page = undefined
})

describe('InstrumentNote', () => {
  it('leaves one line on the instrument, which opens the guide', async () => {
    expect(page!.find('.note-open').text()).toBe('Research')
    expect(page!.find('.lab-note').element.closest('[hidden]')).not.toBeNull()
    await page!.find('.note-open').trigger('click')
    expect(useQuickGuideStore().open).toBe(true)
  })

  it('is read in the guide, and goes back when the guide closes', async () => {
    await openGuide()
    expect(inGuide()).toBe(TEXT)
    guide!.unmount()
    guide = undefined
    await nextTick()
    expect(page!.element.querySelector('.lab-note')?.textContent).toBe(TEXT)
  })

  it('turns a guide open on another page to the page of the instrument', async () => {
    await openGuide()
    await guide!.findAll('.register-tab')[0]!.trigger('click')
    await nextTick()
    expect(guide!.find('.here-note').exists()).toBe(false)
    await page!.find('.note-open').trigger('click')
    await nextTick()
    await nextTick()
    expect(inGuide()).toBe(TEXT)
  })

  it('leaves the place to the instrument in front', async () => {
    await openGuide()
    shown.value = Other
    await nextTick()
    await nextTick()
    expect(inGuide()).toBe('Another text.')
  })
})
