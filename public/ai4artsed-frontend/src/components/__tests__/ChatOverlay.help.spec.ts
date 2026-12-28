/**
 * Help's conversation panel (components/ChatOverlay.vue, UCD-502):
 *
 * - The message being sent goes out once, as `message`. The history is the
 *   conversation before it; the backend appends `message` itself, and taken
 *   after the push the model read the message joined to itself.
 * - A page that opens Help by itself on arrival does not take the cursor. A
 *   click on the mask does.
 * - On a page that keeps nothing (`ephemeral`) the session's run id is a
 *   leftover from an earlier page: its stored conversation is not loaded, and
 *   no run id is sent.
 */
import { describe, it, expect, beforeEach, afterEach, vi, type Mock } from 'vitest'
import { nextTick } from 'vue'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'

vi.mock('axios', () => ({ default: { get: vi.fn(), post: vi.fn() } }))
const { route } = vi.hoisted(() => ({ route: { path: '/' } }))
vi.mock('vue-router', () => ({ useRoute: () => route }))
vi.mock('@/lib/chatTurn', () => ({ chatTurn: vi.fn() }))
vi.mock('@/composables/useSpeech', async () => {
  const { ref } = await import('vue')
  return {
    primeSpeech: vi.fn(),
    useSpeech: () => ({
      speak: vi.fn(async () => {}),
      stop: vi.fn(),
      isAvailable: ref(false),
      loadStatus: vi.fn(async () => {}),
      speakingKey: ref(null),
      pendingKey: ref(null),
      blockedKey: ref(null),
    }),
  }
})

import axios from 'axios'
import i18n from '@/i18n'
import { chatTurn } from '@/lib/chatTurn'
import { useCurrentSession } from '@/composables/useCurrentSession'
import { usePageContextStore } from '@/stores/pageContext'
import ChatOverlay from '../ChatOverlay.vue'

const get = axios.get as unknown as Mock
const turn = chatTurn as unknown as Mock

let wrapper: VueWrapper | undefined

async function open(path: string) {
  route.path = path
  wrapper = mount(ChatOverlay, {
    attachTo: document.body,
    global: { plugins: [i18n], stubs: { FigureMask: true } },
  })
  await flushPromises()
  await nextTick()
  return wrapper
}

const textarea = () => wrapper!.find('textarea')
const historyLoads = () => get.mock.calls.filter(([url]) => String(url).startsWith('/api/chat/history/'))

async function clickMask() {
  await wrapper!.find('.chat-toggle-icon').trigger('click')
  await flushPromises()
  await nextTick()
}

async function say(text: string) {
  await textarea().setValue(text)
  await textarea().trigger('keydown', { key: 'Enter' })
  await flushPromises()
  await nextTick()
}

beforeEach(() => {
  localStorage.clear()
  setActivePinia(createPinia())
  i18n.global.locale.value = 'en'
  get.mockReset()
  get.mockResolvedValue({ data: { history: [] } })
  turn.mockReset()
  turn.mockImplementation(async () => ({ reply: 'answer', thinking: null }))
  useCurrentSession().clearSession()
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

describe('ChatOverlay: the message goes out once', () => {
  it('sends the conversation before the message as history', async () => {
    await open('/no-address')
    await clickMask()

    await say('first question')
    const [, firstBody] = turn.mock.calls[0]!
    expect(firstBody.message).toBe('first question')
    expect(firstBody.history).toEqual([])

    await say('second question')
    const [, secondBody] = turn.mock.calls[1]!
    expect(secondBody.message).toBe('second question')
    expect(secondBody.history).toEqual([
      { role: 'user', content: 'first question' },
      { role: 'assistant', content: 'answer' },
    ])
  })
})

describe('ChatOverlay: who opened it decides the cursor', () => {
  it('leaves the cursor where it is when the page opens help by itself', async () => {
    // /x2x-flow has an address, and this machine has not seen it yet.
    await open('/x2x-flow')
    expect(textarea().exists()).toBe(true)
    expect(document.activeElement).not.toBe(textarea().element)
  })

  it('takes the cursor when the mask is clicked', async () => {
    await open('/no-address')
    await clickMask()
    expect(document.activeElement).toBe(textarea().element)
  })
})

describe('ChatOverlay: a page that keeps nothing', () => {
  it('loads no stored conversation and sends no run id', async () => {
    useCurrentSession().updateSession('run_from_an_earlier_page')
    usePageContextStore().setPageContext({
      activeViewType: 'ai_persona', pageContent: {}, ephemeral: true,
    })
    await open('/no-address')
    await clickMask()
    expect(historyLoads()).toEqual([])

    await say('a question')
    expect(turn.mock.calls[0]![1].run_id).toBeUndefined()
  })

  it('loads it on a page that keeps its runs', async () => {
    useCurrentSession().updateSession('run_of_this_page')
    usePageContextStore().setPageContext({ activeViewType: 'x2x_flow', pageContent: {} })
    await open('/no-address')
    await clickMask()
    expect(historyLoads()).toEqual([['/api/chat/history/run_of_this_page']])
  })

  it('loads nothing when the session changes under an open panel', async () => {
    usePageContextStore().setPageContext({
      activeViewType: 'ai_persona', pageContent: {}, ephemeral: true,
    })
    await open('/no-address')
    await clickMask()
    useCurrentSession().updateSession('run_finished_beside_it')
    await flushPromises()
    expect(historyLoads()).toEqual([])
  })
})

describe('ChatOverlay: the mask is at home in the header', () => {
  let place: HTMLElement
  const overlay = () => (wrapper!.find('.chat-overlay').element as HTMLElement).style

  beforeEach(() => {
    place = document.createElement('span')
    place.setAttribute('data-figure-home', '')
    place.getBoundingClientRect = () => new DOMRect(470, 12, 44, 44)
    document.body.appendChild(place)
  })
  afterEach(() => place.remove())

  it('stands on the place the header keeps for it', async () => {
    await open('/no-address')
    expect(overlay().right).toBe(`${window.innerWidth - 514}px`)
    expect(overlay().bottom).toBe(`${window.innerHeight - 56}px`)
  })

  it('drops a place that was kept while it rested on the page', async () => {
    localStorage.setItem('trashy-position', JSON.stringify({ right: 20, bottom: 20 }))
    await open('/no-address')
    expect(overlay().right).toBe(`${window.innerWidth - 514}px`)
    expect(localStorage.getItem('trashy-position')).toBeNull()
  })

  it('stays where somebody has put it, and goes home on a double click', async () => {
    localStorage.setItem('help-mask-position', JSON.stringify({ right: 60, bottom: 70 }))
    await open('/no-address')
    expect(overlay().right).toBe('60px')
    expect(overlay().bottom).toBe('70px')
    await wrapper!.find('.chat-toggle-icon').trigger('dblclick')
    expect(overlay().right).toBe(`${window.innerWidth - 514}px`)
    expect(localStorage.getItem('help-mask-position')).toBeNull()
  })
})
