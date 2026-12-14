import { afterEach, describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { defineComponent, h } from 'vue'
import i18n from '@/i18n'
import ResonaEntityCard, { type LibraryDossierView } from '../ResonaEntityCard.vue'
import FlowCard from '../FlowCard.vue'

// A library document names, under its title, the address at which the work
// opens in a browser: the DOI's resolver link where the library records one.
const DOI = 'https://doi.org/10.5406/21518009.51.1.14'

function card(props: Record<string, unknown>) {
  return mount(ResonaEntityCard, {
    props: { kind: 'document', name: 'Curious Encounters with AI', ...props },
    global: { plugins: [i18n] },
  })
}

const dossier = (more: Partial<LibraryDossierView> = {}): LibraryDossierView => ({
  doc_id: 'lin-2025',
  title: 'Curious Encounters with AI',
  authors: 'Yen-Ju Lin',
  year: '2025',
  quelle: 'Visual Arts Research',
  url: '',
  profile: 'A profile.',
  sections: [],
  glossary: [],
  ...more,
})

describe('ResonaEntityCard — the address under the title', () => {
  it('stands under the title on the front and opens in a new tab', () => {
    const w = card({ link: DOI, compact: true, cite: 'Yen-Ju Lin (2025)' })
    const a = w.get('a.ec-work-link')
    expect(a.attributes('href')).toBe(DOI)
    expect(a.attributes('target')).toBe('_blank')
    expect(a.attributes('rel')).toContain('noopener')
    expect(a.text()).toBe(DOI)
    const order = Array.from((w.element as HTMLElement).children).map((el) => el.className)
    expect(order.indexOf('ec-name')).toBe(order.findIndex((c) => c.includes('ec-work-link')) - 1)
  })

  it('takes the address the opened card reads, for a card laid down before it had one', () => {
    const w = card({ focused: true, dossier: dossier({ link: DOI }) })
    const a = w.get('a.ec-focus-work-link')
    expect(a.attributes('href')).toBe(DOI)
    expect(w.get('.ec-focus-title').element.nextElementSibling).toBe(a.element)
  })

  it('does not repeat the address among the source lines', () => {
    const w = card({ focused: true, dossier: dossier({ url: DOI, link: DOI }) })
    expect(w.findAll('.ec-focus-source-line').map((l) => l.text())).toEqual(['Visual Arts Research'])
  })

  it('shows no address where the record has none that a browser opens', () => {
    expect(card({ link: '' }).find('a.ec-work-link').exists()).toBe(false)
    expect(card({ link: 'unesdoc.unesco.org/x' }).find('a.ec-work-link').exists()).toBe(false)
  })

  it('keeps a click on the address from opening or dragging the card', async () => {
    let reached = 0
    const Host = defineComponent({
      setup: () => () => h('div', { onClick: () => { reached += 1 }, onPointerdown: () => { reached += 1 } },
        [h(ResonaEntityCard, { kind: 'document', name: 'T', link: DOI })]),
    })
    const w = mount(Host, { global: { plugins: [i18n] }, attachTo: document.body })
    const a = w.get('a.ec-work-link')
    a.element.addEventListener('click', (e) => e.preventDefault())
    await a.trigger('pointerdown')
    await a.trigger('click')
    expect(reached).toBe(0)
    w.unmount()
  })
  it('takes the empty address of the opened card over the one it was laid down with', () => {
    const w = card({ focused: true, link: DOI, dossier: dossier({ link: '' }) })
    expect(w.find('a.ec-focus-work-link').exists()).toBe(false)
  })

  it('does not repeat the address among the source lines in another spelling', () => {
    const w = card({
      focused: true,
      dossier: dossier({ url: 'http://dx.doi.org/10.5406%2F21518009.51.1.14/', link: DOI }),
    })
    expect(w.findAll('.ec-focus-source-line').map((l) => l.text())).toEqual(['Visual Arts Research'])
  })
})

describe('ResonaEntityCard — the address on a card that turns by holding', () => {
  afterEach(() => {
    vi.useRealTimers()
  })

  function onTable() {
    return mount(FlowCard, {
      attachTo: document.body,
      slots: { default: () => [h(ResonaEntityCard, { kind: 'document', name: 'T', link: DOI })] },
      global: { plugins: [i18n] },
    })
  }

  it('starts no hold, and Enter on it does not turn the card', async () => {
    vi.useFakeTimers()
    const w = onTable()
    const a = w.get('a.ec-work-link')
    a.element.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, isPrimary: true }))
    await vi.advanceTimersByTimeAsync(600)
    expect(w.classes()).not.toContain('flipped')
    expect(w.find('.face').classes()).not.toContain('hold-progress')
    await a.trigger('keydown.enter')
    expect(w.classes()).not.toContain('flipped')
    w.unmount()
  })
})
