/**
 * What stands on the back of a card, and the sign that copies each section.
 *
 * The Flow's back showed one text, and a person who had written a prompt,
 * given it a perspective and had it adapted for a model could not tell which
 * stage that text was. The back now has a section for each stage, and every
 * section has a small copy sign that puts the section's text in the platform's
 * hand.
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia } from 'pinia'
import i18n from '@/i18n'
import { useAppClipboard } from '@/composables/useAppClipboard'
import MediaCardBack from '../MediaCardBack.vue'

function back(props: Record<string, unknown>) {
  return mount(MediaCardBack, { props, global: { plugins: [i18n] } })
}

const stages = {
  original: 'a cat on a roof',
  originalLabel: 'Original prompt',
  intercepted: 'a feline above the town',
  interceptedLabel: 'Interception result',
  adapted: 'photograph of a feline above the town, soft light',
  adaptedLabel: 'Adaption result',
}

afterEach(() => {
  useAppClipboard().clear()
  vi.unstubAllGlobals()
})

describe('the sections of the record on the back of a card', () => {
  it('stand in the order of the run: original, interception, adaption', () => {
    const w = back(stages)

    const heads = w.findAll('.mcb-head-text').map((h) => h.text())
    expect(heads).toEqual(['Original prompt', 'Interception result', 'Adaption result'])
    const texts = w.findAll('.mcb-prompt').map((p) => p.text())
    expect(texts).toEqual([stages.original, stages.intercepted, stages.adapted])
  })

  it('keep the plain name for a run that changed nothing', () => {
    const w = back({ prompt: 'a cat on a roof' })

    expect(w.findAll('.mcb-head-text').map((h) => h.text())).toEqual(['Prompt'])
  })

  it('leave a stage out when the page names none for it', () => {
    const w = back({ original: stages.original, intercepted: stages.intercepted })

    expect(w.findAll('.mcb-prompt')).toHaveLength(0)
  })
})

describe('the copy sign of a section', () => {
  it('puts the text of THAT section in the platform hand and in the system clipboard', async () => {
    const writeText = vi.fn(() => Promise.resolve())
    vi.stubGlobal('navigator', { clipboard: { writeText } })
    const w = back({ ...stages, prompt: 'trigger, ' + stages.adapted })

    const signs = w.findAll('.mcb-copy')
    // original, interception, adaption, prompt
    expect(signs).toHaveLength(4)
    await signs[1]!.trigger('click')

    expect(useAppClipboard().appClipboard.value).toBe(stages.intercepted)
    expect(writeText).toHaveBeenCalledWith(stages.intercepted)
  })

  it('still copies into the platform hand where the browser refuses the system clipboard', async () => {
    vi.stubGlobal('navigator', {
      clipboard: { writeText: () => Promise.reject(new Error('no access')) },
    })
    const w = back({ prompt: 'a cat on a roof' })

    await w.find('.mcb-copy').trigger('click')

    expect(useAppClipboard().appClipboard.value).toBe('a cat on a roof')
  })

  it('is not drawn on a section that has no text to take', () => {
    const w = back({ motivation: null })

    expect(w.findAll('.mcb-head-text')).toHaveLength(1)
    expect(w.findAll('.mcb-copy')).toHaveLength(0)
  })
})

describe('the AI marking read out of the file', () => {
  const composite =
    'http://cv.iptc.org/newscodes/digitalsourcetype/compositeWithTrainedAlgorithmicMedia'
  const generated = 'http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia'

  it.each([
    [composite, 'x2xFlow.aiMarkModified'],
    [generated, 'x2xFlow.aiMarkYes'],
  ])('names %s as %s', async (digital_source_type, key) => {
    vi.stubGlobal('fetch', vi.fn(async () => new Response(
      JSON.stringify({ present: true, marked: true, digital_source_type }),
      { status: 200, headers: { 'content-type': 'application/json' } },
    )))
    const w = mount(MediaCardBack, {
      props: { runId: 'run_1', mediaType: 'image', mediaUrl: '/api/media/image/run_1' },
      global: { plugins: [createPinia(), i18n] },
    })
    await flushPromises()

    expect(w.text()).toContain(i18n.global.t(key))
  })
})
