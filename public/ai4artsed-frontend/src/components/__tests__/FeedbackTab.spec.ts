import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'

const { listMock, updateMock } = vi.hoisted(() => ({
  listMock: vi.fn(),
  updateMock: vi.fn(),
}))

vi.mock('@/services/labApi', () => ({
  feedbackApi: {
    list: listMock,
    update: updateMock,
    screenshotUrl: (id: number) => `/api/lab/feedback/${id}/screenshot`,
  },
}))

import i18n from '@/i18n'
import FeedbackTab from '../FeedbackTab.vue'

let wrapper: VueWrapper | undefined

const SAMPLE_REPORTS = [
  {
    id: 5,
    user_id: 2,
    user_display_name: 'Kursleitung A',
    user_identifier: 'edu@example.org',
    course_id: 1,
    course_name: 'Seminar KI',
    category: 'bug',
    message: 'Kartenfokus klemmt auf kleinem Bildschirm.',
    has_screenshot: false,
    screenshot_url: null,
    context: { path: '/together', view_type: 'resona', safety_level: 'youth' },
    status: 'open',
    github_issue_url: null,
    admin_note: '',
    created_at: '2026-12-08T14:00:00Z',
  },
  {
    id: 4,
    user_id: null,
    user_display_name: null,
    user_identifier: null,
    course_id: null,
    course_name: null,
    category: 'idea',
    message: 'Export als ZIP wäre hilfreich.',
    has_screenshot: false,
    screenshot_url: null,
    context: {},
    status: 'resolved',
    github_issue_url: 'https://github.com/joeriben/AI4ArtsEd/issues/101',
    admin_note: 'Umgesetzt.',
    created_at: '2026-12-07T10:00:00Z',
  },
]

beforeEach(() => {
  listMock.mockReset()
  updateMock.mockReset()
  i18n.global.locale.value = 'de'
  listMock.mockResolvedValue({
    data: {
      reports: SAMPLE_REPORTS.map((r) => ({ ...r })),
      counts: { open: 1, triaged: 0, issue_created: 0, resolved: 1 },
    },
  })
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

describe('FeedbackTab (admin reports view)', () => {
  it('lists reports, filters by status, and saves triage updates', async () => {
    wrapper = mount(FeedbackTab, {
      global: { plugins: [i18n], stubs: { Teleport: true } },
    })
    await flushPromises()

    expect(wrapper.findAll('.fb-card')).toHaveLength(2)
    expect(wrapper.text()).toContain('Kartenfokus klemmt')
    expect(wrapper.text()).toContain('Gelöschtes Konto')

    // Filter to open only
    await wrapper.findAll('.fb-pill')[1]!.trigger('click')
    expect(wrapper.findAll('.fb-card')).toHaveLength(1)

    // Update status + GitHub URL + note
    const card = wrapper.find('.fb-card')
    await card.find('select').setValue('issue_created')
    await card.find('input[type="url"]').setValue('https://github.com/joeriben/AI4ArtsEd/issues/555')
    await card.find('textarea').setValue('Bereinigtes Ticket angelegt.')

    updateMock.mockResolvedValue({
      data: {
        report: {
          ...SAMPLE_REPORTS[0],
          status: 'issue_created',
          github_issue_url: 'https://github.com/joeriben/AI4ArtsEd/issues/555',
          admin_note: 'Bereinigtes Ticket angelegt.',
        },
      },
    })

    await card.find('form').trigger('submit.prevent')
    await flushPromises()

    expect(updateMock).toHaveBeenCalledWith(5, {
      status: 'issue_created',
      github_issue_url: 'https://github.com/joeriben/AI4ArtsEd/issues/555',
      admin_note: 'Bereinigtes Ticket angelegt.',
    })
  })
})
