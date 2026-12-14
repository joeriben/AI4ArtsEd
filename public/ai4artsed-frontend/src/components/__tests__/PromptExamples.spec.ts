import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import { createI18n } from 'vue-i18n'
import PromptExamples, { type PromptExample } from '../PromptExamples.vue'
import { en } from '@/i18n/en'
import { de } from '@/i18n/de'

function makeI18n(locale: 'en' | 'de' = 'de') {
  return createI18n({ legacy: false, locale, fallbackLocale: 'en', messages: { en, de } })
}

describe('PromptExamples', () => {
  it('renders nothing when items is empty', () => {
    const wrapper = mount(PromptExamples, {
      props: { items: [] },
      global: { plugins: [makeI18n('de')] },
    })
    expect(wrapper.find('select.pe-select').exists()).toBe(false)
  })

  it('renders native <select> with optgroups, default label and emits pick + update:chosen', async () => {
    const items: PromptExample[] = [
      { id: 's1', label: 'Satz eins', fill: ['Satz eins'], group: 'Alltag' },
      { id: 's2', label: 'Satz zwei', fill: ['Satz zwei'], group: 'Alltag' },
      { id: 's3', label: 'Freier Satz', fill: ['Freier Satz'] },
    ]
    const wrapper = mount(PromptExamples, {
      props: { items, current: '' },
      global: { plugins: [makeI18n('de')] },
    })
    const sel = wrapper.find('select.pe-select')
    expect(sel.exists()).toBe(true)
    expect(wrapper.find('option[value=""]').text()).toBe('Beispiel-Prompts')
    expect(wrapper.find('optgroup[label="Alltag"]').exists()).toBe(true)

    await sel.setValue('s2')
    expect(wrapper.emitted('pick')?.[0]?.[0]).toMatchObject({ id: 's2' })
    expect(wrapper.emitted('update:chosen')?.[0]?.[0]).toMatchObject({ id: 's2' })

    // Editing the field drops the selection back to the heading
    await wrapper.setProps({ current: 'Satz zwei geändert' })
    expect((sel.element as HTMLSelectElement).value).toBe('')
    expect(wrapper.emitted('update:chosen')?.at(-1)?.[0]).toBeNull()
  })

  it('tracks multi-field tuples and concept weights and drops choice on any operand or weight edit', async () => {
    const weighted: PromptExample[] = [
      {
        id: 'bus_block',
        label: 'ein roter Bus auf einer Straße + ein blaues Hochhaus an einem Platz',
        fill: ['ein roter Bus auf einer Straße', 'ein blaues Hochhaus an einem Platz'],
        weights: [1.0, 1.0],
      },
      {
        id: 'house_no_windows',
        label: 'ein Haus − Fenster',
        fill: ['ein Haus', 'Fenster'],
        weights: [1.0, -1.0],
      },
    ]

    const wrapper = mount(PromptExamples, {
      props: {
        items: weighted,
        current: ['ein roter Bus auf einer Straße', 'ein blaues Hochhaus an einem Platz'],
        currentWeights: [1.0, 1.0],
      },
      global: { plugins: [makeI18n('de')] },
    })

    const sel = wrapper.find('select.pe-select')
    await sel.setValue('house_no_windows')
    await wrapper.setProps({
      current: ['ein Haus', 'Fenster'],
      currentWeights: [1.0, -1.0],
    })
    expect((sel.element as HTMLSelectElement).value).toBe('house_no_windows')

    // Changing weight drops choice
    await wrapper.setProps({ currentWeights: [1.0, 1.0] })
    expect((sel.element as HTMLSelectElement).value).toBe('')

    // Re-pick and change second operand -> drops choice
    await sel.setValue('house_no_windows')
    await wrapper.setProps({ current: ['ein Haus', 'Fenster'], currentWeights: [1.0, -1.0] })
    await wrapper.setProps({ current: ['ein Haus', 'Türen'] })
    expect((sel.element as HTMLSelectElement).value).toBe('')
  })
})
