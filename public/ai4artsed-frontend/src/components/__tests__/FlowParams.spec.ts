import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import i18n from '@/i18n'
import FlowParams from '../FlowParams.vue'
import type { ChoiceRow } from '@/lib/runChoices'

i18n.global.locale.value = 'en'
const shown = (rows: ChoiceRow[]) => mount(FlowParams, { props: { rows, opener: null }, global: { plugins: [i18n] } })

describe('FlowParams: the values under the model chip', () => {
  it('pages one step at a time and stops at the end of the line', async () => {
    const list = shown([{ name: 'ratio', steps: ['16:9', '1:1', '9:16'], default: '1:1', value: '16:9' }])
    expect(list.find('.on').text()).toBe('16:9')
    const [before, after] = list.findAll('.turn')
    expect(before!.attributes('aria-disabled')).toBe('true')
    await before!.trigger('click')
    expect(list.emitted('choose')).toBeUndefined()
    await after!.trigger('click')
    expect(list.emitted('choose')).toEqual([['ratio', '1:1']])
  })

  it('names the case the prompt or the first picture decides, and a sound that may end earlier', () => {
    const list = shown([
      { name: 'ratio', steps: [null, '1:1'], default: null, value: null },
      { name: 'seconds', steps: [null, 10], default: null, value: null },
      { name: 'seconds', steps: [30, 60], default: 60, value: 60, longest: true },
    ])
    expect(list.findAll('.on').map((v) => v.text())).toEqual(['as the image', 'by prompt', 'up to 60 s'])
  })
})
