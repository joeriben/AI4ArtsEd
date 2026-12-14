import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { ref } from 'vue'

const { submitMock } = vi.hoisted(() => ({
  submitMock: vi.fn(),
}))

vi.mock('@/services/labApi', () => ({
  feedbackApi: { submit: submitMock },
}))
vi.mock('vue-router', () => ({
  useRoute: () => ({
    path: '/together',
    fullPath: '/together?invite=secret#frag',
    name: 'together',
  }),
}))
vi.mock('@/composables/useCurrentSession', () => ({
  useCurrentSession: () => ({ currentSession: ref({ runId: 'run_session_42' }) }),
}))

import i18n from '@/i18n'
import FeedbackModal from '../FeedbackModal.vue'
import { useFeedbackModalStore } from '@/stores/feedbackModal'
import { usePageContextStore } from '@/stores/pageContext'
import { useSafetyLevelStore } from '@/stores/safetyLevel'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
  submitMock.mockReset()
  i18n.global.locale.value = 'de'
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

describe('FeedbackModal', () => {
  it('captures diagnostic context transparently and submits feedback report', async () => {
    const pageCtx = usePageContextStore()
    pageCtx.setPageContext({
      activeViewType: 'resona',
      pageDescription: 'Together',
      pageContent: {
        activeModels: ['mistral/mistral-large'],
        surfaceMedia: [{ runId: 'run_surface_99', label: 'card' }],
      },
    })
    const safety = useSafetyLevelStore()
    safety.level = 'youth'
    safety.resolved = true

    const modal = useFeedbackModalStore()
    wrapper = mount(FeedbackModal, {
      global: {
        plugins: [i18n],
        stubs: { Teleport: true },
      },
    })

    modal.show()
    await flushPromises()

    expect(wrapper.find('.fb-context-list').text()).toContain('/together')
    expect(wrapper.find('.fb-context-list').text()).toContain('resona')
    expect(wrapper.find('.fb-context-list').text()).toContain('youth')
    expect(wrapper.find('.fb-context-list').text()).toContain('run_surface_99')

    // Switch category to idea and fill message
    await wrapper.findAll('.fb-cat-btn')[2]!.trigger('click')
    await wrapper.find('#fb-message').setValue('Sichtbare Vorschau für Audio-Karten gewünscht.')

    submitMock.mockResolvedValue({
      data: {
        report: {
          id: 17,
          category: 'idea',
          message: 'Sichtbare Vorschau für Audio-Karten gewünscht.',
        },
      },
    })

    await wrapper.find('form').trigger('submit.prevent')
    await flushPromises()

    expect(submitMock).toHaveBeenCalledTimes(1)
    const arg = submitMock.mock.calls[0]![0]
    expect(arg.category).toBe('idea')
    expect(arg.message).toBe('Sichtbare Vorschau für Audio-Karten gewünscht.')
    expect(arg.context.path).toBe('/together')
    expect(arg.context.path).not.toContain('invite')
    expect(arg.context.path).not.toContain('#frag')
    expect(arg.context.last_run_id).toBe('run_surface_99')
    expect(wrapper.find('.fb-sent').text()).toContain('#17')
  })

  it('rejects disallowed file types client-side', async () => {
    const modal = useFeedbackModalStore()
    wrapper = mount(FeedbackModal, {
      global: { plugins: [i18n], stubs: { Teleport: true } },
    })
    modal.show()
    await flushPromises()

    const input = wrapper.find('input[type="file"]')
    const fakeSvg = new File(['<svg/>'], 'bad.svg', { type: 'image/svg+xml' })
    Object.defineProperty(input.element, 'files', { value: [fakeSvg], configurable: true })
    await input.trigger('change')
    expect(wrapper.find('.fb-error').text()).toContain('PNG')
  })
})
