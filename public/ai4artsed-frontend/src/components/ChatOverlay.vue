<!--
  Variante 1a (UCD-823, 2026-12-20):
  - Exactly ONE 32x32 help anchor (`FigureMask` with `data-figure-corner`) sits in
    the persistent header `.header-nav-links` (`#atelier-help-anchor` in App.vue),
    replacing the former `?` button with zero extra width across all 11 locales.
    When mounted standalone in unit tests without App.vue, `<Teleport>` stays
    disabled so `.chat-toggle-icon` remains directly inside this component.
  - Clicking the mask (or first arrival on an unseen page, or a safety/analysis
    event) opens the non-modal right-hand `HelpDock` (`Kurzanleitung | Dialog`):
    anchored below `.shell-bar` on `.shell-page` views (Latent Lab, Canvas, so
    `.bar-place` and its `wait-ring` stay completely uncovered) and directly
    below `.app-header` on Flow, Together, Challenge, and the start view.
-->
<template>
  <div class="chat-overlay-host">
    <Teleport defer to="#atelier-help-anchor" :disabled="!hasHeaderAnchor">
      <button
        ref="maskRef"
        type="button"
        class="nav-link chat-toggle-icon"
        :class="{ active: isExpanded }"
        data-figure-corner
        :title="maskName"
        :aria-label="maskName"
        :aria-expanded="isExpanded ? 'true' : 'false'"
        @click="onIconClick"
      >
        <FigureMask :size="20" :state="figureState" :interactive="false" />
      </button>
    </Teleport>

    <!-- Optional contextual page offer pill under the header when dock is closed -->
    <button
      v-if="!isExpanded && pageContextStore.offer?.label && !isLoading"
      type="button"
      class="dock-offer-pill"
      :style="{ top: `${dockTopPx}px` }"
      :title="pageContextStore.offer.question || pageContextStore.offer.label"
      :aria-label="pageContextStore.offer.question || pageContextStore.offer.label"
      @click="takeOffer"
    >
      {{ pageContextStore.offer.label }}
    </button>

    <aside
      v-if="isExpanded"
      class="help-dock"
      :style="dockStyle"
      :aria-label="maskName"
    >
      <!-- Header with Kurzanleitung | Dialog switcher -->
      <div class="chat-header">
        <div class="dock-tabs" role="tablist">
          <button
            v-if="resolvedGuide"
            type="button"
            role="tab"
            class="dock-tab"
            :class="{ active: activePane === 'guide' }"
            :aria-selected="activePane === 'guide' ? 'true' : 'false'"
            @click="activePane = 'guide'"
          >
            {{ t('trashy.quickGuideTab') }}
          </button>
          <button
            type="button"
            role="tab"
            class="dock-tab"
            :class="{ active: activePane === 'dialog' }"
            :aria-selected="activePane === 'dialog' ? 'true' : 'false'"
            @click="switchToDialog"
          >
            {{ t('trashy.dialogTab') }}
          </button>
        </div>

        <div class="header-right">
          <button
            v-if="activePane === 'dialog' && pageHasAddress"
            type="button"
            class="address-handle"
            :aria-expanded="shownAddress ? 'true' : 'false'"
            :title="t('trashy.addressTooltip')"
            @click="toggleAddress"
          >{{ shownAddress ? '\u25BE' : '\u25B8' }}</button>
          <button
            type="button"
            class="close-button"
            :title="t('trashy.closeTooltip')"
            @click="collapse"
          >×</button>
        </div>
      </div>

      <!-- Pane 1: Contextual SSoT Quick Guide with inline vector icons -->
      <div
        v-if="resolvedGuide"
        v-show="activePane === 'guide'"
        class="help-dock-guide"
      >
        <!-- Active Latent Lab instrument card (when standing on one of the 28 instruments) -->
        <div v-if="resolvedGuide.instrument" class="guide-inst-focus">
          <div class="guide-kicker">
            Latent Lab · {{ pick(resolvedGuide.group?.title) }}
          </div>
          <h3 class="guide-title">{{ pick(resolvedGuide.instrument.title) }}</h3>
          <div class="guide-modality">
            <InlineIconText :text="pick(resolvedGuide.instrument.modality)" />
          </div>
          <p class="guide-summary">
            <InlineIconText :text="pick(resolvedGuide.instrument.summary)" />
          </p>
        </div>

        <!-- Mode / Entry / Group quick-guide header & steps -->
        <div class="guide-main">
          <template v-if="!resolvedGuide.instrument">
            <h3 class="guide-title">
              <InlineIconText :text="pick(resolvedGuide.guide.title)" />
            </h3>
            <p v-if="resolvedGuide.guide.subtitle" class="guide-sub">
              <InlineIconText :text="pick(resolvedGuide.guide.subtitle)" />
            </p>
          </template>
          <div v-else class="guide-group-subhead">
            {{ pick(resolvedGuide.group?.title) }} — {{ t('trashy.stepsHeading') }}
          </div>

          <p class="guide-intro">
            <InlineIconText :text="pick(resolvedGuide.guide.intro)" />
          </p>

          <div v-if="!resolvedGuide.instrument" class="guide-sec-label">
            {{ t('trashy.stepsHeading') }}
          </div>
          <ol class="guide-steps">
            <li v-for="(st, idx) in resolvedGuide.guide.steps" :key="idx" class="guide-step">
              <span class="guide-step-num">{{ idx + 1 }}</span>
              <div class="guide-step-body">
                <strong class="guide-step-label">
                  <InlineIconText :text="pick(st.label)" />
                </strong>
                <p class="guide-step-text">
                  <InlineIconText :text="pick(st.text)" />
                </p>
              </div>
            </li>
          </ol>

          <!-- Sibling instruments when inside a Latent Lab group -->
          <div v-if="resolvedGuide.siblingInstruments.length" class="guide-siblings">
            <div class="guide-sec-label">
              {{ t('trashy.instrumentsHeading') }} ({{ resolvedGuide.siblingInstruments.length }})
            </div>
            <div class="guide-sibling-links">
              <button v-for="sib in resolvedGuide.siblingInstruments" :key="sib.number" type="button" class="guide-sib-chip" :class="{ current: sib.route === route.path }" @click="goToPlace(sib.route)">{{ pick(sib.title) }}</button>
            </div>
          </div>

          <!-- Group overview links when standing on /latent-lab or /latent-lab/overview -->
          <div v-if="resolvedGuide.showAllGroups" class="guide-siblings">
            <div class="guide-sec-label">6 Gruppen</div>
            <div class="guide-group-list">
              <div v-for="grp in ssotGroups" :key="grp.id" class="guide-group-item">
                <span class="guide-group-name">{{ grp.index }} · {{ pick(grp.title) }}</span>
                <div class="guide-sibling-links">
                  <button v-for="inst in instrumentsOfGroup(grp.index)" :key="inst.number" type="button" class="guide-sib-chip" @click="goToPlace(inst.route)">{{ pick(inst.title) }}</button>
                </div>
              </div>
            </div>
          </div>

          <p v-if="resolvedGuide.guide.further_reading" class="guide-further">
            <InlineIconText :text="pick(resolvedGuide.guide.further_reading)" />
          </p>
        </div>
      </div>

      <!-- Pane 2: Interactive Help Dialogue (v-show keeps textarea mounted for tests & drafts) -->
      <div v-show="activePane === 'dialog' || !resolvedGuide" class="help-dock-dialog">
        <div class="chat-messages" ref="messagesContainer">
          <button
            v-if="shownAddress"
            type="button"
            class="page-address"
            aria-expanded="true"
            @click="toggleAddress"
          >
            <span class="address-arrow" aria-hidden="true">&#9662;</span>
            <span class="address-halves">
              <span class="address-half"><EmphasisText :text="t(shownAddress.storyKey)" /></span>
              <span class="address-half"><EmphasisText :text="t(shownAddress.purposeKey)" /></span>
              <span v-if="shownAddress.noteKey" class="address-half">
                <EmphasisText :text="t(shownAddress.noteKey)" />
              </span>
            </span>
          </button>

          <div v-if="messages.length === 0 && !shownAddress" class="message assistant greeting">
            <div class="message-content">
              <button
                v-if="pageHasAddress"
                type="button"
                class="address-turn"
                aria-expanded="false"
                @click="toggleAddress"
              >
                <span class="address-arrow" aria-hidden="true">&#9656;</span>{{ t('trashy.greeting') }}
              </button>
              <template v-else>{{ openingLine }}</template>
            </div>
          </div>

          <div
            v-for="msg in messages"
            :key="msg.id"
            :class="['message', msg.role]"
          >
            <div class="message-content">
              <MarkdownLiteText v-if="msg.content && msg.role === 'assistant'" :text="msg.content" />
              <div v-else-if="msg.content">{{ msg.content }}</div>
              <div v-else-if="msg.thinking" class="thinking-no-answer">{{ t('trashy.noResponse') }}</div>
              <div v-if="msg.thinking" class="thinking-toggle" @click="toggleThinking(msg.id)">
                <span class="thinking-arrow">{{ expandedThinking.has(msg.id) ? '\u25BE' : '\u25B8' }}</span>
                <span class="thinking-label">{{ t('trashy.internalInference') }}</span>
              </div>
              <MarkdownLiteText
                v-if="msg.thinking && expandedThinking.has(msg.id)"
                :text="msg.thinking"
                class="thinking-text"
              />
            </div>
          </div>

          <!-- Canonical .wait-ring + phase text while waiting -->
          <div v-if="isLoading" class="message assistant loading" role="status" aria-live="polite">
            <div class="message-content">
              <span class="wait-ring chat-wait-ring" aria-hidden="true"></span>
              <span class="loading-text">{{ promptPhaseText || t('trashy.thinking') }}</span>
            </div>
          </div>
          <div v-if="draftRestoredNotice" class="chat-draft-restored" role="alert">
            {{ draftRestoredNotice }}
          </div>
        </div>

        <button
          v-if="pageContextStore.offer?.label && !isLoading"
          type="button"
          class="dock-inline-offer"
          @click="takeOffer"
        >
          {{ pageContextStore.offer.label }}
        </button>

        <div class="chat-input-container">
          <textarea
            v-model="inputMessage"
            :placeholder="t('trashy.placeholder')"
            @keydown.enter.exact.prevent="sendMessage"
            @keydown.shift.enter="inputMessage += '\n'"
            :disabled="isLoading"
            rows="2"
            ref="inputTextarea"
          ></textarea>
          <button
            type="button"
            class="send-button"
            @click="sendMessage"
            :disabled="!canSend"
            :title="t('trashy.sendTooltip')"
          >
            ➤
          </button>
        </div>
      </div>

      <!-- Standing footer: Complete SSoT directory + vector PDFs -->
      <div class="help-dock-footer">
        <button type="button" class="dock-foot-link" @click="emit('openDocs')">
          {{ t('trashy.allPlaces') }}
        </button>
        <a class="dock-foot-link" href="/api/docs/pdf/kurzanleitung" target="_blank" rel="noopener">
          {{ t('trashy.pdfQuickGuide') }}
        </a>
        <a class="dock-foot-link" href="/api/docs/pdf/handbuch" target="_blank" rel="noopener">
          {{ t('trashy.pdfHandbook') }}
        </a>
      </div>
    </aside>
  </div>
</template>

<script setup lang="ts">
import { ref, shallowRef, computed, nextTick, watch, onMounted, onUnmounted, getCurrentInstance } from 'vue'
import { useRoute } from 'vue-router'
import axios from 'axios'
import { useCurrentSession } from '../composables/useCurrentSession'
import { usePageAddressStore, type PageAddress } from '../stores/pageAddress'
import EmphasisText from './EmphasisText.vue'
import MarkdownLiteText from './MarkdownLiteText.vue'
import InlineIconText from './InlineIconText.vue'
import ssotUi from '../generated/ssot_places_ui.json'
import { usePageContextStore } from '../stores/pageContext'
import { useSafetyEventStore } from '../stores/safetyEvent'
import { useAnalysisEventStore } from '../stores/analysisEvent'
import { useUiModeStore } from '../stores/uiMode'
import { useI18n } from 'vue-i18n'
import FigureMask, { type FigureState } from './FigureMask.vue'
import { useSpeech, primeSpeech } from '../composables/useSpeech'
import { safetyBlockKeyForEvent } from '../composables/useGenerationStream'
import { chatTurn } from '../lib/chatTurn'
import { refusalKeyOf, reportRefusal } from '../composables/useLabRun'
import { usePageFigureStore } from '../stores/pageFigure'
import { usePromptPhaseText } from '../composables/usePromptPhaseText'
import { markRunInterrupted, type RunOwner } from '../composables/useRunPlace'

interface BiText {
  de: string
  en: string
}

interface GuideStep {
  label: BiText
  text: BiText
}

interface GuideBlock {
  title: BiText | null
  subtitle: BiText
  navigation: BiText
  intro: BiText
  steps: GuideStep[]
  further_reading: BiText
}

interface Message {
  id: number
  role: 'user' | 'assistant'
  content: string
  thinking?: string | null
  refused?: boolean
}

const props = withDefaults(
  defineProps<{
    figureLabel?: string
  }>(),
  { figureLabel: '' },
)

const emit = defineEmits<{
  openDocs: []
}>()

const { t, locale } = useI18n()
const route = useRoute()
const vm = getCurrentInstance()
function goToPlace(target: string): void {
  const r = vm?.appContext.config.globalProperties.$router as { push?: (p: string) => unknown } | undefined
  if (r && typeof r.push === 'function') void r.push(target)
}
const pageContextStore = usePageContextStore()
const pageFigure = usePageFigureStore()
const pageAddress = usePageAddressStore()
const safetyStore = useSafetyEventStore()
const analysisEventStore = useAnalysisEventStore()
const uiModeStore = useUiModeStore()
const { currentSession } = useCurrentSession()

const helpRun = shallowRef<RunOwner | null>(null)
function nextHelpRun(): RunOwner {
  const run: RunOwner = {}
  helpRun.value = run
  return run
}
const { promptPhaseText } = usePromptPhaseText({ owner: () => helpRun.value })
const draftRestoredNotice = ref('')

const maskName = computed(() => props.figureLabel || t('figure.help'))
const lang = computed<'de' | 'en'>(() => (locale.value === 'de' ? 'de' : 'en'))

function pick(bi: BiText | null | undefined): string {
  if (!bi) return ''
  return bi[lang.value] || bi.en || bi.de || ''
}

// SSoT route resolution for the contextual Kurzanleitung pane
const ssotGroups = ssotUi.groups
const ssotInstruments = ssotUi.instruments

function instrumentsOfGroup(groupIndex: number) {
  return ssotInstruments.filter((inst) => inst.group_index === groupIndex)
}

const resolvedGuide = computed(() => {
  const p = (route.path || '/').replace(/\/+$/, '') || '/'
  if (p === '/') {
    return {
      guide: ssotUi.entry as GuideBlock,
      instrument: null,
      group: null,
      siblingInstruments: [],
      showAllGroups: false,
    }
  }
  const inst = ssotInstruments.find((item) => item.route === p)
  if (inst) {
    const grp = ssotGroups.find((g) => g.index === inst.group_index) ?? null
    if (grp) {
      return {
        guide: grp as unknown as GuideBlock,
        instrument: inst,
        group: grp,
        siblingInstruments: instrumentsOfGroup(grp.index),
        showAllGroups: false,
      }
    }
  }
  const wa = ssotUi.work_areas.find(
    (item) => item.route === p || (item.aliases as string[]).includes(p),
  )
  if (wa) {
    return {
      guide: wa as unknown as GuideBlock,
      instrument: null,
      group: null,
      siblingInstruments: [],
      showAllGroups: wa.id === 'latent_lab_overview',
    }
  }
  return null
})

// State
const hasHeaderAnchor = ref(false)
const isExpanded = ref(false)
const activePane = ref<'guide' | 'dialog'>('guide')
const isLoading = ref(false)
const inputMessage = ref('')
const messages = ref<Message[]>([])
let messageIdCounter = 0
const expandedThinking = ref(new Set<number>())

const maskRef = ref<HTMLElement | null>(null)
const messagesContainer = ref<HTMLElement | null>(null)
const inputTextarea = ref<HTMLTextAreaElement | null>(null)

const {
  speak,
  stop: stopSpeaking,
  isAvailable: voiceAvailable,
  loadStatus: loadVoiceStatus,
  speakingKey,
  pendingKey,
  blockedKey,
} = useSpeech()
void loadVoiceStatus()

const figureState = computed<FigureState>(() => {
  if (speakingKey.value !== null) return 'uttering'
  if (blockedKey.value !== null) return 'held'
  if (isLoading.value || pendingKey.value !== null || pageFigure.voiceWaiting) return 'waiting'
  return 'idle'
})

function syncRootDockVar(open: boolean): void {
  if (typeof document === 'undefined') return
  const root = document.documentElement
  if (open) {
    root.dataset.helpDock = 'open'
    root.style.setProperty('--help-dock-open-w', 'min(clamp(340px, 26vw, 400px), calc(100vw - 24px))')
  } else {
    delete root.dataset.helpDock
    root.style.setProperty('--help-dock-open-w', '0px')
  }
}

watch(isExpanded, (open) => {
  syncRootDockVar(open)
  if (!open) stopSpeaking()
})
watch([isLoading, promptPhaseText], ([loading]) => {
  if (loading) void nextTick(() => scrollToBottom())
})

function toggleThinking(messageId: number) {
  const s = new Set(expandedThinking.value)
  if (s.has(messageId)) s.delete(messageId)
  else s.add(messageId)
  expandedThinking.value = s
}

// Page-adaptive vertical anchoring: below .shell-bar on .shell-page views
// (Latent Lab, Canvas), directly below .app-header everywhere else.
const dockTopPx = ref(60)
let boundTimers: ReturnType<typeof setTimeout>[] = []

function measureDockBounds(): void {
  if (typeof document === 'undefined') return
  hasHeaderAnchor.value = !!document.getElementById('atelier-help-anchor')
  const shellBar = document.querySelector<HTMLElement>('.shell-bar')
  if (shellBar) {
    const sb = shellBar.getBoundingClientRect()
    if (sb.height > 0) {
      dockTopPx.value = Math.round(sb.bottom)
      return
    }
  }
  const appHeader = document.querySelector<HTMLElement>('.app-header')
  if (appHeader) {
    const ah = appHeader.getBoundingClientRect()
    if (ah.height > 0) {
      dockTopPx.value = Math.round(ah.bottom)
      return
    }
  }
  dockTopPx.value = 52
}

function scheduleMeasureBounds(): void {
  measureDockBounds()
  boundTimers.forEach(clearTimeout)
  boundTimers = [120, 450].map((ms) => setTimeout(measureDockBounds, ms))
}

const dockBottomPx = computed(() => ((route.path || '/') === '/' ? 0 : 37))
const dockStyle = computed(() => ({
  top: `${dockTopPx.value}px`,
  bottom: `${dockBottomPx.value}px`,
}))

onMounted(() => {
  scheduleMeasureBounds()
  window.addEventListener('resize', measureDockBounds)
})

onUnmounted(() => {
  syncRootDockVar(false)
  boundTimers.forEach(clearTimeout)
  window.removeEventListener('resize', measureDockBounds)
})

const conversationRunId = computed(() =>
  pageContextStore.ephemeral ? null : (currentSession.value.runId || null),
)

// ---------- Page address & greeting ----------
const shownAddress = ref<PageAddress | null>(null)
const pageHasAddress = computed(() => pageAddress.addressFor(route.path) !== null)

function toggleAddress() {
  shownAddress.value = shownAddress.value ? null : pageAddress.addressFor(route.path)
}

const openingLine = computed(() =>
  route.path === '/' ? t('trashy.greeting') : t('trashy.noPageInfo'),
)

watch(
  () => route.path,
  async () => {
    shownAddress.value = null
    await nextTick()
    scheduleMeasureBounds()
  },
)

watch(() => route.path, () => {
  if (isExpanded.value && !isLoading.value) collapse()
})
watch(
  () => pageContextStore.activeViewType,
  async () => {
    await nextTick()
    scheduleMeasureBounds()
  },
)

const draftContextString = computed(() => pageContextStore.formatForLLM(route.path))

const surfaceMedia = computed(() => {
  if (pageContextStore.ephemeral) return []
  const named = pageContextStore.pageContent.surfaceMedia ?? []
  if (named.length) return named.map((m) => ({ run_id: m.runId, label: m.label }))
  const runId = currentSession.value.runId || ''
  if (!runId) return []
  const label =
    pageContextStore.pageContent.selectedConfig ||
    pageContextStore.activeViewType ||
    'this page'
  return [{ run_id: runId, label }]
})

const canSend = computed(() => inputMessage.value.trim().length > 0 && !isLoading.value)

function switchToDialog() {
  activePane.value = 'dialog'
  void nextTick(() => inputTextarea.value?.focus())
}

async function takeOffer() {
  if (isLoading.value) return
  const asked = pageContextStore.offer?.question
  activePane.value = 'dialog'
  if (!asked) {
    await expand({ focus: true, pane: 'dialog' })
    return
  }
  const draft = inputMessage.value.trim()
  inputMessage.value = draft ? `${draft}\n\n${asked}` : asked
  await expand({ focus: true, pane: 'dialog' })
  await sendMessage()
}

function onIconClick() {
  if (isExpanded.value) collapse()
  else void expand({ focus: true })
}

async function expand(opts: { focus?: boolean; pane?: 'guide' | 'dialog' } = {}) {
  measureDockBounds()
  isExpanded.value = true
  if (opts.pane) {
    activePane.value = opts.pane
  } else if (!resolvedGuide.value) {
    activePane.value = 'dialog'
  } else {
    activePane.value = 'guide'
  }

  shownAddress.value = pageAddress.hasTalked(route.path)
    ? null
    : pageAddress.addressFor(route.path)
  pageAddress.markSeen(route.path)

  await nextTick()
  if (opts.focus && activePane.value === 'dialog') {
    inputTextarea.value?.focus()
  }

  if (conversationRunId.value) {
    await loadChatHistory()
  }
}

function collapse() {
  isExpanded.value = false
}

async function loadChatHistory() {
  const runId = conversationRunId.value
  if (!runId) return

  try {
    const response = await axios.get(`/api/chat/history/${runId}`)
    const history = response.data.history || []

    messages.value = history
      .filter((msg: any) => msg.role !== 'system')
      .map((msg: any, index: number) => ({
        id: index,
        role: msg.role,
        content: msg.content,
      }))

    messageIdCounter = messages.value.length

    await nextTick()
    scrollToBottom()
  } catch (error) {
    console.error('[ChatOverlay] Error loading chat history:', error)
  }
}

async function sendMessage() {
  if (!canSend.value) return

  activePane.value = 'dialog'
  pageAddress.markTalked(route.path)
  primeSpeech()

  const userMessage = inputMessage.value.trim()
  draftRestoredNotice.value = ''
  inputMessage.value = ''

  const historyForBackend = messages.value
    .filter((msg) => !msg.refused)
    .map((msg) => ({
      role: msg.role,
      content: msg.content,
    }))

  const sentId = messageIdCounter++
  messages.value.push({
    id: sentId,
    role: 'user',
    content: userMessage,
  })

  isLoading.value = true
  await nextTick()
  scrollToBottom()

  try {
    const data = await chatTurn(
      '/api/chat/stream',
      {
        message: userMessage,
        run_id: conversationRunId.value ?? undefined,
        surface_media: surfaceMedia.value,
        may_open_media: true,
        draft_context: draftContextString.value || undefined,
        history: historyForBackend,
        language: locale.value,
      },
      { runOwner: nextHelpRun() },
    )

    const assistantReply = data.reply
    const assistantThinking = data.thinking || null

    const replyId = messageIdCounter++
    messages.value.push({
      id: replyId,
      role: 'assistant',
      content: assistantReply,
      thinking: assistantThinking,
    })
    if (voiceAvailable.value) void speak(assistantReply, locale.value, `help:${replyId}`)

    await nextTick()
    scrollToBottom()
  } catch (error) {
    console.error('[ChatOverlay] Error sending message:', error)

    const block = reportRefusal(error)
    if (block) {
      if (block.checkpoint === 'intake' && block.field === 'message') {
        const sent = messages.value.find((m) => m.id === sentId)
        if (sent) sent.refused = true
      }
      return
    }

    const isServerStreamErr =
      !!error &&
      typeof error === 'object' &&
      (error as { name?: string }).name === 'ChatStreamError'
    if (!isServerStreamErr) {
      markRunInterrupted()
      const idx = messages.value.findIndex((m) => m.id === sentId)
      if (idx >= 0) messages.value.splice(idx, 1)
      if (!inputMessage.value.trim()) inputMessage.value = userMessage
      draftRestoredNotice.value = t('llmStatus.draftRestored')
      return
    }
    messages.value.push({
      id: messageIdCounter++,
      role: 'assistant',
      content: t('trashy.sendError'),
    })

    await nextTick()
    scrollToBottom()
  } finally {
    isLoading.value = false
    await nextTick()
    if (activePane.value === 'dialog') inputTextarea.value?.focus()
  }
}

function scrollToBottom() {
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

watch(
  () => currentSession.value.runId,
  async (newRunId, oldRunId) => {
    if (newRunId !== oldRunId && isExpanded.value) {
      if (newRunId) {
        if (messages.value.length > 0) return
        if (conversationRunId.value) await loadChatHistory()
      } else {
        messages.value = []
        messageIdCounter = 0
      }
    }
  },
)

// Watch for safety block events — auto-expand HelpDock on Dialog tab and explain
watch(
  () => safetyStore.pendingBlock,
  async (block) => {
    if (!block) return

    const event = safetyStore.consume()
    if (!event) return

    let explanation: string
    const reason = event.block?.reason || ''

    const blockKey = safetyBlockKeyForEvent({
      block: event.block,
      operational: event.operational,
      generated: event.generated,
      uploadFailed: event.uploadFailed,
    })
    explanation = t(blockKey)
    if (
      event.vlmDescription &&
      (blockKey === 'safetyBlocked.inputImage' || blockKey === 'safetyBlocked.vlm')
    ) {
      explanation += `\n\n*${t('safetyBlocked.vlmSaw')}: "${event.vlmDescription}"*`
    }

    const standing = messages.value[messages.value.length - 1]
    const repeat =
      event.operational &&
      standing?.role === 'assistant' &&
      standing.content === explanation

    const isAgeBlock =
      reason.includes('Kids-Filter') ||
      reason.includes('Kinder-Schutzfilter') ||
      reason.includes('Youth-Filter') ||
      reason.includes('Jugendschutzfilter')

    activePane.value = 'dialog'
    if (!isExpanded.value) {
      measureDockBounds()
      isExpanded.value = true
      await nextTick()
    }
    if (repeat) {
      await nextTick()
      scrollToBottom()
      return
    }

    messages.value.push({
      id: messageIdCounter++,
      role: 'assistant',
      content: explanation,
    })

    await nextTick()
    scrollToBottom()

    const userInput = pageContextStore.pageContent.inputText
    if (isAgeBlock && userInput) {
      await generateSafetySuggestion(userInput, reason)
    }
  },
)

async function generateSafetySuggestion(userInput: string, blockReason: string) {
  const loadingId = messageIdCounter++
  messages.value.push({
    id: loadingId,
    role: 'assistant',
    content: t('safetyBlocked.suggestionLoading'),
  })

  await nextTick()
  scrollToBottom()

  try {
    const suggestionPrompt = `The user tried to generate an image with this prompt: "${userInput}"
This was blocked by a safety filter (reason: ${blockReason}).
Suggest ONE creative alternative prompt that keeps the user's core idea but avoids the problematic aspect. Be brief (1-2 sentences). Do NOT reveal what was blocked or why. Just offer the alternative as a friendly suggestion. Respond in the language of the user's prompt.`

    const data = await chatTurn(
      '/api/chat/stream',
      { message: suggestionPrompt },
      { runOwner: nextHelpRun() },
    )

    const msg = messages.value.find((m) => m.id === loadingId)
    if (msg) msg.content = data.reply
  } catch (error) {
    console.error('[ChatOverlay] Error generating safety suggestion:', error)
    const msg = messages.value.find((m) => m.id === loadingId)
    if (msg) {
      const refusal = refusalKeyOf(error)
      msg.content = refusal ? t(refusal) : t('safetyBlocked.suggestionError')
    }
  }

  await nextTick()
  scrollToBottom()
}

watch(
  () => safetyStore.pendingAnalysis,
  async (analysis) => {
    if (!analysis) return
    const event = safetyStore.consumeAnalysis()
    if (!event || !event.description) return
    messages.value.push({
      id: messageIdCounter++,
      role: 'assistant',
      content: `*${t('safetyBlocked.vlmSaw')}: "${event.description}"*`,
    })
    if (isExpanded.value) {
      await nextTick()
      scrollToBottom()
    }
  },
)

watch(
  () => analysisEventStore.pendingReflection,
  async (pending) => {
    if (!pending) return

    const event = analysisEventStore.consume()
    if (!event || !event.runId) return

    activePane.value = 'dialog'
    if (!isExpanded.value) {
      measureDockBounds()
      isExpanded.value = true
      await nextTick()
    }

    const loadingId = messageIdCounter++
    messages.value.push({
      id: loadingId,
      role: 'assistant',
      content: t('trashy.analysisReflectionLoading'),
    })
    await nextTick()
    scrollToBottom()

    try {
      const userInput =
        pageContextStore.pageContent.inputText ||
        pageContextStore.pageContent.contextPrompt ||
        ''
      const prompt = buildImageAnalysisPrompt(userInput, uiModeStore.mode)

      const data = await chatTurn(
        '/api/chat/stream',
        {
          message: prompt,
          image_path: event.runId,
          draft_context: draftContextString.value || undefined,
          language: locale.value,
        },
        { runOwner: nextHelpRun() },
      )

      const msg = messages.value.find((m) => m.id === loadingId)
      if (msg) msg.content = data.reply || t('trashy.analysisReflectionError')
    } catch (error) {
      console.error('[ChatOverlay] Image analysis failed:', error)
      const msg = messages.value.find((m) => m.id === loadingId)
      if (msg) {
        const refusal = refusalKeyOf(error)
        msg.content = refusal ? t(refusal) : t('trashy.analysisReflectionError')
      }
    }

    await nextTick()
    scrollToBottom()
  },
)

function buildImageAnalysisPrompt(userInput: string, mode: string): string {
  const formatRule =
    'CRITICAL: Your response is shown directly to the user. Start with the first sentence of your analysis. FORBIDDEN: "Okay", "Let me", "I need to", thinking out loud, meta-commentary, restating the task.'

  if (mode === 'easy') {
    return `${formatRule}

Look at this image. The user typed: "${userInput || '(no text)'}"

Write a short, friendly response (3-4 sentences):
1. What do you see?
2. Does it match what the user wanted?
3. What could they try next?

Use the user's language. Be encouraging.`
  }

  if (mode === 'medium') {
    return `${formatRule}

Look at this image. The user's input was: "${userInput || '(no text)'}"

Write a process-oriented reflection (5-8 sentences):
1. What do you see? Key visual elements, composition, mood.
2. How does it relate to the input? What was preserved, what did the AI add?
3. Any unexpected or interesting qualities?
4. One concrete suggestion for what to try next.

Use the user's language. Be warm but push the user to think critically.`
  }

  return `${formatRule}

Look at this image. The user's input was: "${userInput || '(no text)'}"

Write an analytical reflection (6-10 sentences):
1. Visual elements, composition, mood, technical qualities.
2. How does the result relate to the prompt chain? What survived, what is the AI's contribution?
3. Critical reading: hidden assumptions, aesthetic defaults, biases.
4. Concrete directions to explore.

Use the user's language. Be direct and intellectually honest.`
}
</script>

<style scoped>
.chat-overlay-host {
  display: contents;
}

/* Header-anchored 32x32 help button (identical footprint to `.nav-link` in App.vue) */
.chat-toggle-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0.4rem;
  min-width: 32px;
  width: 32px;
  height: 32px;
  box-sizing: border-box;
  background: transparent;
  border: 1px solid transparent;
  border-radius: 4px;
  cursor: pointer;
  overflow: visible;
  transition: background 0.2s ease, border-color 0.2s ease;
}

.chat-toggle-icon:hover {
  background: rgba(255, 255, 255, 0.08);
  border-color: rgba(255, 255, 255, 0.2);
}

.chat-toggle-icon.active {
  background: color-mix(in srgb, var(--figure-tint, #5c8cb0) 16%, transparent);
  border-color: color-mix(in srgb, var(--figure-tint, #5c8cb0) 55%, transparent);
}

.chat-toggle-icon :deep(.figure-mask.is-idle),
.chat-toggle-icon :deep(.figure-mask.is-idle) * {
  animation: none !important;
}

/* Contextual offer pill under header when dock is closed */
.dock-offer-pill {
  position: fixed;
  inset-inline-end: 14px;
  z-index: 975;
  padding: 0.32rem 0.72rem;
  border-radius: 6px;
  border: 1px solid #7a6a3a;
  background: #2a2418;
  color: #e8dfc6;
  font-size: 0.8rem;
  cursor: pointer;
}

.dock-offer-pill:hover {
  background: #3a3222;
  border-color: #a08a4a;
}

/* Right-hand non-modal HelpDock */
.help-dock {
  position: fixed;
  inset-inline-end: 0;
  width: min(clamp(340px, 26vw, 400px), calc(100vw - 24px));
  z-index: 980;
  background: var(--surface-1);
  border-inline-start: 1px solid var(--surface-4);
  border-bottom: 1px solid var(--surface-4);
  box-shadow: -8px 0 24px rgba(0, 0, 0, 0.35);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.chat-header {
  background: var(--surface-2);
  user-select: none;
  padding: 0.55rem 0.75rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  border-bottom: 1px solid var(--surface-4);
  flex-shrink: 0;
}

.dock-tabs {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  padding: 2px;
  border-radius: 6px;
  background: var(--surface-1);
  border: 1px solid var(--surface-4);
}

.dock-tab {
  padding: 0.3rem 0.68rem;
  border: none;
  border-radius: 4px;
  background: transparent;
  color: rgba(255, 255, 255, 0.65);
  font: inherit;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease;
}

.dock-tab:hover {
  color: rgba(255, 255, 255, 0.92);
}

.dock-tab.active {
  background: color-mix(in srgb, var(--figure-tint, #5c8cb0) 26%, var(--surface-3));
  color: #ffffff;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  flex-shrink: 0;
}

.address-handle {
  background: transparent;
  border: none;
  color: var(--figure-tint, #5c8cb0);
  font-size: 0.95rem;
  line-height: 1;
  cursor: pointer;
  padding: 0;
  width: 24px;
  height: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 4px;
  opacity: 0.8;
}

.address-handle:hover {
  opacity: 1;
  background: rgb(var(--surface-4-rgb) / 0.6);
}

.close-button {
  background: transparent;
  border: none;
  color: rgba(255, 255, 255, 0.8);
  font-size: 1.45rem;
  line-height: 1;
  cursor: pointer;
  padding: 0;
  width: 28px;
  height: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 4px;
  transition: background 0.15s ease, color 0.15s ease;
}

.close-button:hover {
  background: rgb(var(--surface-4-rgb) / 0.8);
  color: #ffffff;
}

/* Pane 1: Quick Guide */
.help-dock-guide {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 0.9rem 1rem;
  background: var(--bg-base);
  color: rgba(255, 255, 255, 0.88);
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.guide-inst-focus {
  padding: 0.75rem 0.85rem;
  background: var(--surface-2);
  border: 1px solid var(--surface-4);
  border-inline-start: 3px solid var(--figure-tint, #5c8cb0);
  border-radius: 7px;
}

.guide-kicker {
  font-size: 0.7rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: rgba(255, 255, 255, 0.55);
  margin-bottom: 0.15rem;
}

.guide-title {
  margin: 0;
  font-size: 1.02rem;
  font-weight: 700;
  line-height: 1.3;
  color: #ffffff;
}

.guide-modality {
  margin-top: 0.25rem;
  font-size: 0.8rem;
  color: rgba(255, 255, 255, 0.68);
}

.guide-summary {
  margin: 0.45rem 0 0;
  font-size: 0.84rem;
  line-height: 1.5;
  color: rgba(255, 255, 255, 0.88);
}

.guide-main {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}

.guide-sub {
  margin: -0.35rem 0 0;
  font-size: 0.8rem;
  font-style: italic;
  color: rgba(255, 255, 255, 0.62);
}

.guide-group-subhead {
  font-size: 0.78rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--figure-tint, #5c8cb0);
}

.guide-intro {
  margin: 0;
  font-size: 0.85rem;
  line-height: 1.52;
  color: rgba(255, 255, 255, 0.84);
}

.guide-sec-label {
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: rgba(255, 255, 255, 0.55);
  margin-top: 0.15rem;
}

.guide-steps {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}

.guide-step {
  display: flex;
  align-items: flex-start;
  gap: 0.55rem;
}

.guide-step-num {
  flex: 0 0 20px;
  width: 20px;
  height: 20px;
  margin-top: 1px;
  border-radius: 50%;
  background: color-mix(in srgb, var(--figure-tint, #5c8cb0) 32%, var(--surface-3));
  color: #ffffff;
  font-size: 0.72rem;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.guide-step-body {
  flex: 1;
  min-width: 0;
}

.guide-step-label {
  display: block;
  font-size: 0.84rem;
  font-weight: 600;
  color: #ffffff;
  margin-bottom: 0.12rem;
}

.guide-step-text {
  margin: 0;
  font-size: 0.82rem;
  line-height: 1.48;
  color: rgba(255, 255, 255, 0.82);
}

.guide-siblings {
  padding-top: 0.5rem;
  border-top: 1px solid var(--surface-3);
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.guide-group-list {
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
}

.guide-group-item {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.guide-group-name {
  font-size: 0.78rem;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.78);
}

.guide-sibling-links {
  display: flex;
  flex-wrap: wrap;
  gap: 0.3rem;
}

.guide-sib-chip {
  padding: 0.2rem 0.5rem;
  border-radius: 4px;
  background: var(--surface-2);
  border: 1px solid var(--surface-4);
  color: rgba(255, 255, 255, 0.78);
  font-size: 0.75rem;
  text-decoration: none;
  transition: border-color 0.15s ease, color 0.15s ease;
}

.guide-sib-chip:hover {
  border-color: var(--figure-tint, #5c8cb0);
  color: #ffffff;
}

.guide-sib-chip.current {
  background: color-mix(in srgb, var(--figure-tint, #5c8cb0) 22%, var(--surface-2));
  border-color: var(--figure-tint, #5c8cb0);
  color: #ffffff;
}

.guide-further {
  margin: 0.25rem 0 0;
  padding-top: 0.45rem;
  border-top: 1px solid var(--surface-3);
  font-size: 0.74rem;
  color: rgba(255, 255, 255, 0.5);
}

/* Pane 2: Dialogue */
.help-dock-dialog {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  background: var(--bg-base);
}

.chat-messages {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 0.9rem;
  display: flex;
  flex-direction: column;
  gap: 0.7rem;
  background: var(--bg-base);
}

.chat-messages::-webkit-scrollbar,
.help-dock-guide::-webkit-scrollbar {
  width: 7px;
}

.chat-messages::-webkit-scrollbar-track,
.help-dock-guide::-webkit-scrollbar-track {
  background: var(--surface-2);
}

.chat-messages::-webkit-scrollbar-thumb,
.help-dock-guide::-webkit-scrollbar-thumb {
  background: var(--surface-4);
  border-radius: 4px;
}

.message {
  display: flex;
  max-width: 88%;
  animation: fadeIn 0.25s ease;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.message.user {
  align-self: flex-end;
}

.message.assistant {
  align-self: flex-start;
}

.message-content {
  padding: 0.68rem 0.9rem;
  border-radius: 10px;
  font-size: 0.87rem;
  line-height: 1.42;
  word-wrap: break-word;
  white-space: pre-wrap;
}

.thinking-toggle {
  display: flex;
  align-items: center;
  gap: 4px;
  cursor: pointer;
  margin-bottom: 0.35rem;
  user-select: none;
}

.thinking-toggle:hover .thinking-label {
  color: #bbb;
}

.thinking-arrow {
  font-size: 0.7rem;
  color: #666;
}

.thinking-label {
  font-size: 0.75rem;
  font-style: italic;
  color: #777;
}

.thinking-text {
  display: block;
  font-size: 0.78rem;
  font-style: italic;
  color: #888;
  line-height: 1.4;
  padding: 0.4rem 0.5rem;
  margin-top: 0.3rem;
  border-inline-start: 2px solid var(--surface-3);
  word-wrap: break-word;
}

.thinking-no-answer {
  font-size: 0.8rem;
  font-style: italic;
  color: #999;
  margin-bottom: 0.3rem;
}

.message.user .message-content {
  background: var(--figure-tint, #5c8cb0);
  color: #ffffff;
  border-bottom-right-radius: 4px;
}

.message.assistant .message-content {
  background: var(--surface-3);
  color: #e0e0e0;
  border-bottom-left-radius: 4px;
}

.message.greeting .message-content {
  background: color-mix(in srgb, var(--figure-tint, #5c8cb0) 16%, transparent);
  border: 1px solid var(--figure-tint, #5c8cb0);
  color: #d4edb8;
  font-style: italic;
}

.page-address {
  display: flex;
  align-items: flex-start;
  gap: 0.5rem;
  width: 100%;
  padding: 0.1rem 0 0.4rem;
  padding-inline-start: 0.75rem;
  border: none;
  border-inline-start: 2px solid var(--figure-tint, #5c8cb0);
  background: transparent;
  color: #cfcabf;
  font: inherit;
  font-size: 0.84rem;
  line-height: 1.48;
  text-align: start;
  cursor: pointer;
}

.page-address:hover {
  color: #e6e1d6;
}

.address-halves {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

.address-arrow {
  flex-shrink: 0;
  font-size: 0.7rem;
  font-style: normal;
  line-height: 1.9;
  color: #666;
}

.address-turn {
  display: block;
  padding: 0;
  border: none;
  background: transparent;
  color: inherit;
  font: inherit;
  text-align: start;
  cursor: pointer;
}

.message.loading .message-content {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  background: var(--surface-3);
  color: #999;
}

.chat-wait-ring {
  display: inline-flex;
  align-items: center;
  flex: 0 0 auto;
  color: var(--figure-tint, #5c8cb0);
}

.chat-wait-ring::after {
  margin-inline-start: 0;
  vertical-align: 0;
}

@media (prefers-reduced-motion: reduce) {
  .chat-wait-ring::after {
    animation: none;
    border-color: var(--figure-tint, #5c8cb0);
  }
}

.loading-text {
  font-size: 0.84rem;
}

.chat-draft-restored {
  font-size: 0.8rem;
  line-height: 1.4;
  color: #ef9a9a;
  padding: 0.2rem 0.2rem 0;
}

.dock-inline-offer {
  margin: 0 0.75rem 0.45rem;
  padding: 0.32rem 0.65rem;
  border-radius: 6px;
  border: 1px solid #7a6a3a;
  background: #2a2418;
  color: #e8dfc6;
  font-size: 0.78rem;
  text-align: start;
  cursor: pointer;
}

.dock-inline-offer:hover {
  background: #3a3222;
  border-color: #a08a4a;
}

.chat-input-container {
  padding: 0.65rem 0.75rem;
  background: var(--surface-2);
  border-top: 1px solid var(--surface-4);
  display: flex;
  gap: 0.45rem;
  align-items: flex-end;
  flex-shrink: 0;
}

.chat-input-container textarea {
  flex: 1;
  background: var(--bg-base);
  border: 1px solid var(--surface-4);
  border-radius: 7px;
  padding: 0.58rem 0.7rem;
  color: #ffffff;
  font-family: inherit;
  font-size: 0.86rem;
  resize: none;
  max-height: 80px;
}

.chat-input-container textarea:focus {
  outline: none;
  border-color: var(--figure-tint, #5c8cb0);
}

.chat-input-container textarea:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.send-button {
  width: 36px;
  height: 36px;
  background: var(--figure-tint, #5c8cb0);
  border: none;
  border-radius: 7px;
  color: #ffffff;
  font-size: 1.05rem;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.send-button:hover:not(:disabled) {
  background: #e79eaf;
}

.send-button:disabled {
  background: var(--surface-4);
  color: #666;
  cursor: not-allowed;
}

/* Standing footer links */
.help-dock-footer {
  padding: 0.45rem 0.75rem;
  background: var(--surface-1);
  border-top: 1px solid var(--surface-4);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.4rem;
  flex-shrink: 0;
}

.dock-foot-link {
  background: transparent;
  border: none;
  padding: 0.12rem 0.2rem;
  font: inherit;
  font-size: 0.73rem;
  color: rgba(255, 255, 255, 0.66);
  text-decoration: none;
  cursor: pointer;
}

.dock-foot-link:hover {
  color: #ffffff;
  text-decoration: underline;
}
</style>
