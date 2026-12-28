<!--
  The one mask, and the conversation that belongs to it where that conversation
  exists.

  There is exactly ONE mask per page and it stands here — app level, draggable,
  at home in the header between the sign-in field and the mode selector (since
  2026-12-24). It is HELP, on every page.

  Two surfaces had claimed it for themselves: the workshop and the contesting
  surface declared the mask to BE their agent, put it in the middle of the page
  and had no panel at all. Those masks are the normal help mask now, because an
  agent is what it does on the page, in text, voice and the things it makes, and
  a figure standing in for it is a second and emptier claim about the same thing.

  What follows from that:
    - The mask is drawn on every page and in every state, open or closed. It is
      the one place the agent's state is shown, and closing over it with its own
      panel would take that away exactly while something is running.
    - The panel opens AT the mask — beside or below it, following it when it is
      dragged — because it is that mask's utterance opening up and not a second
      thing that happens to sit in the same corner.
-->
<template>
  <!-- The mask GLIDES (transition on .chat-overlay below). The sign is clamped
       to the viewport against where the mask actually stands, so it is placed
       again whenever that glide comes to rest. -->
  <div class="chat-overlay" :class="{ gliding: hasGlide }" :style="overlayPositionStyle" @transitionend="placeSign">
    <!-- The mask. Draggable, double-click resets its place. -->
    <button
      ref="maskRef"
      class="chat-toggle-icon"
      :class="{ 'is-dragging': isDragging }"
      data-figure-corner
      @mousedown="startDrag"
      @click="onIconClick"
      @dblclick="resetPosition"
      :title="maskName"
      :aria-label="maskName"
    >
      <!-- The figure takes neither the pointer nor a name of its own: this
           button already carries the click, the drag, the double-click reset
           and the accessible name — which says WHICH agent stands here. -->
      <FigureMask :size="iconSize" :state="figureState" :interactive="false" />
    </button>

    <!-- The sign. A page hands over a question, not an answer, so what the
         figure says is drawn from what it already knows about the page. It
         exists only while the conversation is closed — once it is open the sign
         has done its work — and only where there is a conversation to open. -->
    <button
      v-if="!isExpanded && pageContextStore.offer?.label && !isLoading"
      ref="signRef"
      class="trashy-sign"
      :class="{ below: signBelow }"
      :style="{ '--sign-shift': `${signShift}px` }"
      :title="pageContextStore.offer.question || pageContextStore.offer.label"
      :aria-label="pageContextStore.offer.question || pageContextStore.offer.label"
      @click="takeOffer"
    >
      {{ pageContextStore.offer.label }}
    </button>

    <!-- The conversation (resizable), standing at the mask.
         v-if, not v-else: v-else binds to the nearest preceding v-if sibling,
         and the sign above is one. Written as v-else this rendered the panel on
         every page that has no sign. -->
    <!-- The panel belongs to help. It opens on a page that owns its agent for
         ONE thing: a refused upload, which is explained here and nowhere else
         on the platform. Without that exception the workshop board holds a
         child's picture back and says nothing at all — the panel was gated on
         help alone until 2026-09-04, while the watcher below already believed
         it opened everywhere. What stands there is the explanation and nothing
         else: no line to write in, no address, no greeting. -->
    <div v-if="isExpanded" class="chat-window" :style="chatWindowStyle">
      <!-- Resize handles at corners -->
      <div class="resize-handle resize-nw" @mousedown.prevent="startResize('nw', $event)"></div>
      <div class="resize-handle resize-ne" @mousedown.prevent="startResize('ne', $event)"></div>
      <div class="resize-handle resize-sw" @mousedown.prevent="startResize('sw', $event)"></div>
      <div class="resize-handle resize-se" @mousedown.prevent="startResize('se', $event)"></div>
      <!-- Header -->
      <!-- No figure in here: the one mask stands outside the panel and stays
           visible while it is open, which is where the state is read. -->
      <!-- The panel is dragged by its own head. The mask carries the same
           drag, but it stands BESIDE the panel and not on it, so a hand that
           wants to move the window reaches for the title bar and found nothing
           there until now. Both feed the same startDrag: what moves is the box
           that holds mask and panel together. -->
      <div class="chat-header" @mousedown="startDragFromHeader">
        <span class="chat-title">{{ t('trashy.title') }}</span>
        <div class="header-right">
          <!-- The address, on request. Once a conversation has been held here
               it no longer comes up by itself, and a request needs somewhere to
               be made: the arrow inside the greeting goes away with the greeting
               the moment there are messages, which is exactly when that rule
               takes effect. So the handle stands in the head, where it is there
               whatever else the panel is holding. Only on pages that say
               something about themselves - elsewhere there is nothing to turn
               over. -->
          <button
            v-if="pageHasAddress"
            class="address-handle"
            :aria-expanded="shownAddress ? 'true' : 'false'"
            :title="t('trashy.addressTooltip')"
            @click="toggleAddress"
          >{{ shownAddress ? '\u25BE' : '\u25B8' }}</button>
          <button class="close-button" @click="collapse" :title="t('trashy.closeTooltip')">×</button>
        </div>
      </div>

      <!-- Messages Container -->
      <div class="chat-messages" ref="messagesContainer">
        <!-- What the page says about itself: authored text, put up unchanged,
             the page speaking and never an answer. It is shaped so it cannot be
             mistaken for one — no bubble, full width, the page's own agent
             colour down its side. It comes up by itself the first time this
             machine opens help here; after that it is only ever shown on
             request, and the request is the line below. -->
        <button
          v-if="shownAddress"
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

        <!-- Initial greeting (only if no messages) -->
        <div v-if="messages.length === 0 && !shownAddress" class="message assistant greeting">
          <div class="message-content">
            <!-- On a page that has an address, this line is also where it is
                 found again. The arrow is the whole affordance and the greeting
                 is the button's own name: the address gets no control of its
                 own, because one already stands where it would go. -->
            <button
              v-if="pageHasAddress"
              class="address-turn"
              aria-expanded="false"
              @click="toggleAddress"
            >
              <span class="address-arrow" aria-hidden="true">&#9656;</span>{{ t('trashy.greeting') }}
            </button>
            <template v-else>{{ openingLine }}</template>
          </div>
        </div>

        <!-- Message History -->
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

        <!-- Canonical .wait-ring + phase text while waiting (clock lives in LlmConnectionStatus) -->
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

      <!-- Input Container. Only where this conversation is the page's: on a
           page that brings its own agent the panel stands open for one
           explanation, and a line to write in would put a second conversation
           beside the one the page holds. -->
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
          class="send-button"
          @click="sendMessage"
          :disabled="!canSend"
          :title="t('trashy.sendTooltip')"
        >
          ➤
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, shallowRef, computed, nextTick, watch, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import axios from 'axios'
import { useCurrentSession } from '../composables/useCurrentSession'
import { usePageAddressStore, type PageAddress } from '../stores/pageAddress'
import EmphasisText from './EmphasisText.vue'
import MarkdownLiteText from './MarkdownLiteText.vue'
import { usePageContextStore } from '../stores/pageContext'
import { useSafetyEventStore } from '../stores/safetyEvent'
import { useAnalysisEventStore } from '../stores/analysisEvent'
import { useUiModeStore } from '../stores/uiMode'
import { useI18n } from 'vue-i18n'
import { getLanguageDir } from '@/i18n'
import FigureMask, { type FigureState } from './FigureMask.vue'
import { useSpeech, primeSpeech } from '../composables/useSpeech'
import { safetyBlockKeyForEvent } from '../composables/useGenerationStream'
import { chatTurn } from '../lib/chatTurn'
import { refusalKeyOf, reportRefusal } from '../composables/useLabRun'
import { usePageFigureStore } from '../stores/pageFigure'
import { usePromptPhaseText } from '../composables/usePromptPhaseText'
import { markRunInterrupted, type RunOwner } from '../composables/useRunPlace'

interface Message {
  id: number
  role: 'user' | 'assistant'
  content: string
  thinking?: string | null
  /** A message the intake refused. It stays on screen and is not sent again
   *  as history. */
  refused?: boolean
}

const props = withDefaults(
  defineProps<{
    /** The mask's name, already translated — its accessible name and tooltip. */
    figureLabel?: string
  }>(),
  { figureLabel: '' },
)

const { t, locale } = useI18n()

const pageFigure = usePageFigureStore()
// The stream of Help's own turn: the bubble follows it, not a Together turn
// or a generation running on the same page.
const helpRun = shallowRef<RunOwner | null>(null)
function nextHelpRun(): RunOwner {
  const run: RunOwner = {}
  helpRun.value = run
  return run
}
const { promptPhaseText } = usePromptPhaseText({ owner: () => helpRun.value })
const draftRestoredNotice = ref('')

/** Never empty: a button that opens a conversation has to have an accessible
 *  name even where a host forgot to pass one. */
const maskName = computed(() => props.figureLabel || t('figure.help'))

// State
const isExpanded = ref(false)
const isLoading = ref(false)
const inputMessage = ref('')
const messages = ref<Message[]>([])
let messageIdCounter = 0
const expandedThinking = ref(new Set<number>())

/**
 * Help speaks its answers, when the voice is switched on in the main menu.
 *
 * Not on request, per answer, the way Persona offers it: this is a
 * conversation, and a conversation that has to be clicked into sound is a text
 * with a button. `isAvailable` already carries the switch, so there is nothing
 * to ask here beyond it.
 */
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

/**
 * What the one mask shows.
 *
 * Speaking is part of it now that help speaks. The three speech keys are the
 * platform's single mechanism for that (composables/useSpeech, read the same way
 * resona.vue reads them); waiting for an ANSWER still comes from this
 * component's own loading flag, and the platform voice's waiting reaches it too
 * — an address that takes seconds must not leave the figure sitting idle.
 */
const figureState = computed<FigureState>(() => {
  if (speakingKey.value !== null) return 'uttering'
  if (blockedKey.value !== null) return 'held'
  if (isLoading.value || pendingKey.value !== null || pageFigure.voiceWaiting) return 'waiting'
  return 'idle'
})

// Closing the panel ends the voice with it. Anything else would leave a
// sentence being spoken by a window that is no longer there.
watch(isExpanded, open => { if (!open) stopSpeaking() })
watch([isLoading, promptPhaseText], ([loading]) => {
  if (loading) void nextTick(() => scrollToBottom())
})

function toggleThinking(messageId: number) {
  const s = new Set(expandedThinking.value)
  if (s.has(messageId)) s.delete(messageId)
  else s.add(messageId)
  expandedThinking.value = s
}

// Drag state
const isDragging = ref(false)
const userPosition = ref<{ right: number; bottom: number } | null>(null)

// Resize state
const RESIZE_STORAGE_KEY = 'trashy-size'
const chatSize = ref({ width: 380, height: 520 })
const MIN_WIDTH = 300
const MIN_HEIGHT = 350
const MAX_WIDTH = 700
const MAX_HEIGHT = 900
const isResizing = ref(false)

const savedSize = localStorage.getItem(RESIZE_STORAGE_KEY)
if (savedSize) {
  try {
    const parsed = JSON.parse(savedSize)
    chatSize.value = {
      width: Math.max(MIN_WIDTH, Math.min(MAX_WIDTH, parsed.width || 380)),
      height: Math.max(MIN_HEIGHT, Math.min(MAX_HEIGHT, parsed.height || 520))
    }
  } catch { /* ignore */ }
}

/** How far the panel stands off the mask. Small on purpose: they are one thing,
 *  and a wide gap makes them read as two objects that happen to be near each
 *  other. */
const PANEL_GAP = 8

/** What the panel would measure if nothing stood in its way: its stored size,
 *  held inside the viewport so it can never be cut off at an edge. What it
 *  ACTUALLY measures is panelBox, which may take it down further to keep it off
 *  the mask. */
const panelSize = computed(() => ({
  w: Math.min(chatSize.value.width, viewportWidth.value - 2 * CHAT_MIN_MARGIN),
  h: Math.min(chatSize.value.height, viewportHeight.value - 120),
}))

/**
 * The mask's box in viewport coordinates, derived from the very offsets the
 * overlay is positioned with — so the panel is placed against where the mask
 * ACTUALLY is: dragged, or at home in the header.
 * The overlay shrink-wraps the mask, so its top-left corner IS this point.
 */
const maskRect = computed(() => {
  const size = iconSize.value
  return {
    left: viewportWidth.value - collapsedRight.value - size,
    top: viewportHeight.value - collapsedBottom.value - size,
    size,
  }
})

/**
 * Where the panel stands, as an offset from the mask's own top-left corner.
 *
 * It is a child of the overlay, so this offset is all it needs and the two move
 * as one: a drag moves the overlay and carries the panel with it, with no frame
 * in which they are apart.
 *
 * Below the mask by default, left-aligned with it; above it when there is no
 * room below; beside it when there is room on neither. The panel never covers
 * the mask — the mask is where its state is shown, and it has to stay readable
 * while the panel is open. Only the axis that is NOT holding the two together
 * is clamped into the viewport, so clamping slides the panel ALONG the mask and
 * can never detach it.
 */
/** Which side of the mask the panel is laid on. */
type Side = 'below' | 'above' | 'right' | 'left'

const panelBox = computed(() => {
  const m = maskRect.value
  const vw = viewportWidth.value
  const vh = viewportHeight.value

  // From the header the panel opens under everything that runs across the top
  // of the page, so that the bar of the surface, where a run is started, stays
  // free. Past that bar it stands at the mask.
  const under = Math.max(
    m.top + m.size + PANEL_GAP,
    m.top < barsBottom.value ? barsBottom.value + PANEL_GAP : 0,
  )

  // The four strips of free room around the mask, each already minus the gap it
  // keeps to the mask and the margin it keeps to the viewport edge.
  const strip = {
    below: vh - CHAT_MIN_MARGIN - under,
    above: m.top - PANEL_GAP - CHAT_MIN_MARGIN,
    right: vw - CHAT_MIN_MARGIN - (m.left + m.size + PANEL_GAP),
    left: m.left - PANEL_GAP - CHAT_MIN_MARGIN,
  }

  /** The panel laid into one strip, taken down to what that strip holds. */
  function lay(side: Side) {
    const vertical = side === 'below' || side === 'above'
    const w = vertical ? panelSize.value.w : Math.min(panelSize.value.w, strip[side])
    const h = vertical ? Math.min(panelSize.value.h, strip[side]) : panelSize.value.h
    // Only the axis that is NOT holding the two together is slid along, so
    // sliding can move the panel BESIDE the mask but can never detach it.
    // It reads on from the mask: in the languages that read from the right the
    // two are flush on the right.
    const flush = getLanguageDir(locale.value) === 'rtl' ? m.left + m.size - w : m.left
    const alongL = Math.max(CHAT_MIN_MARGIN, Math.min(vw - w - CHAT_MIN_MARGIN, flush))
    const alongT = Math.max(CHAT_MIN_MARGIN, Math.min(vh - h - CHAT_MIN_MARGIN, m.top))
    if (side === 'below') return { w, h, left: alongL, top: under }
    if (side === 'above') return { w, h, left: alongL, top: m.top - PANEL_GAP - h }
    if (side === 'right') return { w, h, left: m.left + m.size + PANEL_GAP, top: alongT }
    return { w, h, left: m.left - PANEL_GAP - w, top: alongT }
  }

  // Below by default, then above, then beside — the order a hand reads in. The
  // first side that holds the panel WHOLE wins.
  const order: Side[] = ['below', 'above', 'right', 'left']
  const fits = (side: Side) =>
    (side === 'below' || side === 'above' ? panelSize.value.h : panelSize.value.w) <= strip[side]
  const whole = order.find(fits)

  // Nowhere holds it whole. The panel is then made smaller — it is NOT laid over
  // the mask. The mask is the one place the machine's state is shown, and it has
  // to stay readable while the panel is open; a panel that covers it takes that
  // away exactly while something is running. Of the four sides, the one that
  // leaves the largest panel wins.
  const side: Side = whole ?? order.reduce<Side>((best, s) => {
    const a = lay(s), b = lay(best)
    return a.w * a.h > b.w * b.h ? s : best
  }, 'below')

  const box = lay(side)
  return {
    w: Math.max(0, box.w),
    h: Math.max(0, box.h),
    left: box.left - m.left,
    top: box.top - m.top,
    side,
  }
})

const chatWindowStyle = computed(() => ({
  width: `${panelBox.value.w}px`,
  height: `${panelBox.value.h}px`,
  left: `${panelBox.value.left}px`,
  top: `${panelBox.value.top}px`,
}))

let resizeCorner = ''
let resizeStart = { x: 0, y: 0, w: 0, h: 0 }

function startResize(corner: string, event: MouseEvent) {
  isResizing.value = true
  resizeCorner = corner
  resizeStart = { x: event.clientX, y: event.clientY, w: chatSize.value.width, h: chatSize.value.height }
  document.body.style.cursor = corner === 'nw' || corner === 'se' ? 'nwse-resize' : 'nesw-resize'
  window.addEventListener('mousemove', onResize)
  window.addEventListener('mouseup', endResize)
}

function onResize(event: MouseEvent) {
  const dx = event.clientX - resizeStart.x
  const dy = event.clientY - resizeStart.y

  let newW = resizeStart.w
  let newH = resizeStart.h

  if (resizeCorner.includes('e')) newW = resizeStart.w + dx
  if (resizeCorner.includes('w')) newW = resizeStart.w - dx
  if (resizeCorner.includes('s')) newH = resizeStart.h + dy
  if (resizeCorner.includes('n')) newH = resizeStart.h - dy

  chatSize.value = {
    width: Math.max(MIN_WIDTH, Math.min(MAX_WIDTH, newW)),
    height: Math.max(MIN_HEIGHT, Math.min(MAX_HEIGHT, newH))
  }
}

function endResize() {
  isResizing.value = false
  document.body.style.cursor = ''
  localStorage.setItem(RESIZE_STORAGE_KEY, JSON.stringify(chatSize.value))
  window.removeEventListener('mousemove', onResize)
  window.removeEventListener('mouseup', endResize)
}

// Where somebody has put the mask. The key is new since the mask lives in the
// header (2026-12-24): a place kept under the old one was chosen against a mask
// that rested on the page, and would hold it there.
const STORAGE_KEY = 'help-mask-position'
localStorage.removeItem('trashy-position')
const savedPosition = localStorage.getItem(STORAGE_KEY)
if (savedPosition) {
  try {
    userPosition.value = JSON.parse(savedPosition)
  } catch {
    // Invalid JSON, ignore
  }
}

// Reactive viewport dimensions (makes overlayPositionStyle re-evaluate on resize)
const viewportWidth = ref(window.innerWidth)
const viewportHeight = ref(window.innerHeight)

// ---------- Where the mask is at home ----------
//
// In the header, between the sign-in field and the mode selector, on every page
// and at every width. App.vue keeps an empty place there ([data-figure-home]),
// so the header itself holds the room and nothing in it lies under the mask.
// The size of that place is the size of the mask.
//
// Measured and not computed: where the place is follows from the width of the
// window, the language and what the header holds, and it is mirrored in the
// languages that read from the right.

/** The place as it stands in App.vue's stylesheet, until it has been measured. */
const iconSize = ref(44)
const homeLeft = ref(0)
const homeTop = ref(0)
/** The lower edge of what runs across the top of the page: the header, and in
 *  the Latent Lab and on the canvas the bar of the surface under it. */
const barsBottom = ref(0)

function measureHome(): void {
  const place = document.querySelector<HTMLElement>('[data-figure-home]')
  if (!place) return
  const box = place.getBoundingClientRect()
  if (!box.width) return
  iconSize.value = Math.round(box.width)
  homeLeft.value = box.left
  homeTop.value = box.top
}

function measureBars(): void {
  barsBottom.value = Math.max(0, ...Array.from(
    document.querySelectorAll('.app-header, .shell-bar'),
    (bar) => bar.getBoundingClientRect().bottom,
  ))
}

/** The mask glides from place to place, and stands at once where it is first
 *  drawn. */
const hasGlide = ref(false)

function onWindowResize() {
  viewportWidth.value = window.innerWidth
  viewportHeight.value = window.innerHeight
  measureHome()
  measureBars()

  // Re-clamp a place somebody chose so the mask stays in the viewport
  if (userPosition.value) {
    userPosition.value = withinViewport(userPosition.value)
    localStorage.setItem(STORAGE_KEY, JSON.stringify(userPosition.value))
  }
}

/** The place moves when anything beside it in the header changes its width: the
 *  name of the course, the language, the pictures arriving. */
let headerWatch: ResizeObserver | null = null

onMounted(() => {
  measureHome()
  measureBars()
  requestAnimationFrame(() => requestAnimationFrame(() => { hasGlide.value = true }))
  const place = document.querySelector('[data-figure-home]')
  if (place?.parentElement && typeof ResizeObserver !== 'undefined') {
    headerWatch = new ResizeObserver(measureHome)
    headerWatch.observe(place.parentElement)
    for (const beside of place.parentElement.children) headerWatch.observe(beside)
  }
  window.addEventListener('resize', onWindowResize)
  // The page loaded into is a first call too. Without this the rule would only
  // start working at the first route CHANGE, and the page somebody actually
  // arrives on — the one they were sent a link to — would say nothing.
  greetPage(route.path)
})
onUnmounted(() => {
  if (signSettle) clearTimeout(signSettle)
  headerWatch?.disconnect()
  window.removeEventListener('resize', onWindowResize)
})

// Refs
const messagesContainer = ref<HTMLElement | null>(null)
const inputTextarea = ref<HTMLTextAreaElement | null>(null)

// Session context
const { currentSession } = useCurrentSession()

// Page context (Träshy knows about current page state)
// Using Pinia store instead of inject (works across component tree siblings)
const pageContextStore = usePageContextStore()
const route = useRoute()

// The run this conversation is kept with. None on a page that keeps nothing:
// the session's run id there is a leftover from an earlier page, and neither
// its stored conversation is loaded nor this one written into it.
const conversationRunId = computed(() =>
  pageContextStore.ephemeral ? null : (currentSession.value.runId || null)
)

// The language turns the header round where it reads from the right.
watch(locale, () => { void nextTick(measureHome) })

// A page brings its bar along and builds it in its own time, later than the
// panel that opens with the page.
let barTimers: ReturnType<typeof setTimeout>[] = []
watch([() => route.path, isExpanded], () => {
  barTimers.forEach(clearTimeout)
  barTimers = [0, 300, 1200].map((ms) => setTimeout(measureBars, ms))
})
onUnmounted(() => barTimers.forEach(clearTimeout))

// ---------- What the page says about itself ----------
//
// The address is AUTHORED text, held as two i18n keys in stores/pageAddress and
// put on screen unchanged. Nothing here sends it anywhere: it is not a message,
// it never enters `messages`, and it therefore never reaches /api/chat and is
// never spoken — the speaking in this component happens to replies alone, in
// sendMessage.
const pageAddress = usePageAddressStore()

/** The address standing at the top of this panel, or null.
 *
 *  Held rather than derived from the route, because it is a thing that has been
 *  turned ON — by the first opening of the panel on a page that still owes its
 *  address, or by a hand afterwards — and the route alone cannot say which. */
const shownAddress = ref<PageAddress | null>(null)

/** Whether this page says anything about itself at all. Where it does not,
 *  nothing about this panel changes: no arrow, nothing to turn over. */
const pageHasAddress = computed(() => pageAddress.addressFor(route.path) !== null)

function toggleAddress() {
  shownAddress.value = shownAddress.value ? null : pageAddress.addressFor(route.path)
}

/** What the panel opens with on a page that says nothing about itself.
 *
 *  The platform's greeting stood there, and it reads as though the place had
 *  been covered — of the 37 places of the platform eleven carry an address
 *  (stores/pageAddress.ts), so it stood in for one nearly everywhere. The panel
 *  now says which of the two it is. The greeting stays on the start page only. */
const openingLine = computed(() =>
  route.path === '/' ? t('trashy.greeting') : t('trashy.noPageInfo'),
)

// An address belongs to the page that says it. Left standing across a route
// change it would introduce the page the visitor has just left.
watch(() => route.path, () => { shownAddress.value = null })

/**
 * What help does when a page comes up.
 *
 * A page this machine has not been on before opens the panel by itself with
 * what that page says about itself. A page it has been on does not — and if the
 * panel was standing open from the page before, it closes, because what was in
 * it belonged to that page.
 *
 * The one exception is an answer still coming in. Closing the panel on a route
 * change would cut a running request off mid-sentence and leave no trace of it,
 * which is a worse thing than a panel that stays open one page too long.
 */
function greetPage(path: string): void {
  if (pageAddress.unseenAddressFor(path)) {
    // Opened by the page, not by the visitor: the cursor stays where it is.
    void expand()
    return
  }
  if (isExpanded.value && !isLoading.value) collapse()
}

// Declared after the watcher that clears the address, so it runs after it: Vue
// calls watchers in the order they were set up, and this one puts the new page's
// address in place.
watch(() => route.path, path => greetPage(path))

// Safety event store — auto-expand Träshy when safety blocks occur
const safetyStore = useSafetyEventStore()

// Analysis event store — expand Träshy with reflection when image analysis completes
const analysisEventStore = useAnalysisEventStore()
const uiModeStore = useUiModeStore()

// Build draft context string for LLM
const draftContextString = computed(() => {
  return pageContextStore.formatForLLM(route.path)
})

/** The runs this page is holding, named so the model can ask for one. A
 *  surface that produces several at once (the comparisons) names them itself;
 *  everywhere else it is the one run of the current session. */
const surfaceMedia = computed(() => {
  if (pageContextStore.ephemeral) return []
  const named = pageContextStore.pageContent.surfaceMedia ?? []
  if (named.length) return named.map(m => ({ run_id: m.runId, label: m.label }))
  const runId = currentSession.value.runId || ''
  if (!runId) return []
  const label = pageContextStore.pageContent.selectedConfig
    || pageContextStore.activeViewType
    || 'this page'
  return [{ run_id: runId, label }]
})

// Chat window dimensions (reactive — chatSize is resizable)
const CHAT_MIN_MARGIN = 10 // Minimum margin from viewport edges

/** A place on the page, held inside the viewport. The mask's home is not held:
 *  it is the header's, and nearer to the edge than a dragged mask may go. */
function withinViewport(place: { right: number; bottom: number }): { right: number; bottom: number } {
  const maxRight = viewportWidth.value - iconSize.value - CHAT_MIN_MARGIN
  const maxBottom = viewportHeight.value - iconSize.value - CHAT_MIN_MARGIN
  return {
    right: Math.max(CHAT_MIN_MARGIN, Math.min(maxRight, place.right)),
    bottom: Math.max(CHAT_MIN_MARGIN, Math.min(maxBottom, place.bottom)),
  }
}

// How far the mask sits from the right and bottom edges. Their own computeds
// because the style, the sign and the start of a drag all have to agree on
// where the mask is.
const maskPlace = computed(() =>
  userPosition.value
    ? withinViewport(userPosition.value)
    : {
        right: viewportWidth.value - homeLeft.value - iconSize.value,
        bottom: viewportHeight.value - homeTop.value - iconSize.value,
      },
)
const collapsedRight = computed(() => maskPlace.value.right)
const collapsedBottom = computed(() => maskPlace.value.bottom)

/** Height the sign needs over the icon; under that it hangs below instead. */
const SIGN_CLEARANCE = 44

/** At home in the header, or dragged to the top, the mask has no room above it. */
const signBelow = computed(
  () => viewportHeight.value - collapsedBottom.value - iconSize.value < SIGN_CLEARANCE,
)

/**
 * The sign is centred over the mask, and the mask stands at an edge. A sign
 * wider than the room beside it would be cut off there, so it is moved back in
 * — the lean and the wave stay, only the centre moves.
 *
 * Both places are MEASURED and not derived from collapsedRight, because the
 * mask glides and stands elsewhere until it has arrived.
 */
const signRef = ref<HTMLElement | null>(null)
const maskRef = ref<HTMLElement | null>(null)
const signShift = ref(0)

function placeSign() {
  const sign = signRef.value
  const mask = maskRef.value
  if (!sign || !mask) {
    signShift.value = 0
    return
  }
  const m = mask.getBoundingClientRect()
  const centre = m.left + m.width / 2
  const half = sign.offsetWidth / 2
  const overLeft = centre - half - CHAT_MIN_MARGIN
  const overRight = centre + half - (viewportWidth.value - CHAT_MIN_MARGIN)
  signShift.value = overLeft < 0 ? -overLeft : overRight > 0 ? -overRight : 0
}

/** The mask GLIDES to a new place over 0.6s (the transition on .chat-overlay),
 *  so measuring at nextTick clamps the sign against the place it is leaving. */
let signSettle: ReturnType<typeof setTimeout> | null = null

function schedulePlaceSign() {
  void nextTick(placeSign)
  if (signSettle) clearTimeout(signSettle)
  signSettle = setTimeout(placeSign, 650)
}

watch(
  () => [
    pageContextStore.offer?.label,
    isExpanded.value,
    viewportWidth.value,
    collapsedRight.value,
    collapsedBottom.value,
    isDragging.value,
  ] as const,
  schedulePlaceSign,
  { immediate: true },
)

// Where the MASK stands, open or closed. The panel has no place of its own: it
// is a child of this box and is placed against it by panelOffset, so it follows
// the mask wherever the mask goes.
const overlayPositionStyle = computed(() => ({
  right: `${collapsedRight.value}px`,
  left: 'auto',
  bottom: `${collapsedBottom.value}px`,
  top: 'auto',
}))

// Double-click to reset to default position
function resetPosition() {
  userPosition.value = null
  localStorage.removeItem(STORAGE_KEY)
}

// Drag handlers - track if we actually dragged (vs just clicked)
let dragStartMouse = { x: 0, y: 0 }
let dragStartPosition = { right: 0, bottom: 0 }
let hasDragged = false

// Draggable open as well as closed: the panel is a child of this box, so it
// travels with the mask, and a conversation you cannot move out of the way is
// the reason people close one.
/** The same drag, taken at the panel's title bar. A mousedown that starts on a
 *  control in the header belongs to that control, not to the drag. */
function startDragFromHeader(event: MouseEvent) {
  if ((event.target as HTMLElement).closest('button')) return
  startDrag(event)
}

function startDrag(event: MouseEvent) {
  hasDragged = false
  isDragging.value = true

  // Store mouse start position
  dragStartMouse = { x: event.clientX, y: event.clientY }

  // Store current icon position — read from the same computeds the style uses,
  // so a figure that has never been dragged does not jump to a different place
  // the moment it is grabbed.
  dragStartPosition = { right: collapsedRight.value, bottom: collapsedBottom.value }

  document.body.style.cursor = 'grabbing'

  window.addEventListener('mousemove', onDrag)
  window.addEventListener('mouseup', endDrag)

  event.preventDefault()
}

function onDrag(event: MouseEvent) {
  if (!isDragging.value) return

  // Check if we've moved enough to count as a drag (5px threshold)
  const dx = event.clientX - dragStartMouse.x
  const dy = event.clientY - dragStartMouse.y
  if (Math.abs(dx) > 5 || Math.abs(dy) > 5) {
    hasDragged = true
  }

  // Moving mouse RIGHT (positive dx) → decrease "right" value
  // Moving mouse DOWN (positive dy) → decrease "bottom" value
  userPosition.value = withinViewport({
    right: dragStartPosition.right - dx,
    bottom: dragStartPosition.bottom - dy,
  })
}

function endDrag() {
  isDragging.value = false
  document.body.style.cursor = ''

  if (userPosition.value && hasDragged) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(userPosition.value))
  }

  window.removeEventListener('mousemove', onDrag)
  window.removeEventListener('mouseup', endDrag)
}

// Click handler: only expand if we didn't drag
// Taking the sign asks the page's question in the visitor's name, so the answer
// arrives as an answer and not as a text the page was hiding.
async function takeOffer() {
  if (isLoading.value) return
  const asked = pageContextStore.offer?.question
  // A sign without a question opens the conversation and says nothing in the
  // visitor's name: there are no prepared lines to click.
  if (!asked) {
    await expand({ focus: true })
    return
  }

  // Somebody who typed something and then took the sign meant to keep both.
  const draft = inputMessage.value.trim()

  // Assigned BEFORE expanding: expand() awaits loadChatHistory(), which has no
  // timeout — a stalled history request left the window open, the sign gone and
  // the question never asked.
  inputMessage.value = draft ? `${draft}\n\n${asked}` : asked
  await expand({ focus: true })
  await sendMessage()
}

/**
 * The one click on the one mask: it opens and closes help's conversation, which
 * stands at the mask. On every page.
 */
function onIconClick(event: MouseEvent) {
  if (hasDragged) {
    event.preventDefault()
    event.stopPropagation()
    return
  }
  if (isExpanded.value) collapse()
  else expand({ focus: true })
}

// Computed
const canSend = computed(() => {
  return inputMessage.value.trim().length > 0 && !isLoading.value
})

// Methods
/**
 * `focus` is for an opening somebody asked for (the mask, the page's sign). A
 * page that opens Help by itself on arrival leaves the cursor where it is: the
 * visitor came to the page, not to the help, and typing would land here.
 */
async function expand(opts: { focus?: boolean } = {}) {
  isExpanded.value = true

  // What the panel opens with is what the page says about itself, the first
  // time and every time after. From the second visit to a page on, clicking
  // Help shows that same orientation text and not the standard sentence.
  //
  // It stops coming up by itself once somebody has actually talked here: from
  // then on it is only ever fetched by hand, and the arrow in the head is where
  // that hand reaches.
  //
  // The standard sentence is therefore left with exactly the pages that say
  // nothing about themselves, the start page among them. Marked seen at the
  // moment of opening and not when it is read: what is being remembered is
  // that the page has already introduced itself here.
  // Decided anew at every opening, in both directions. Only setting it would
  // leave an address that was turned over by hand standing through the next
  // opening, and "only on request" would quietly stop holding.
  shownAddress.value = pageAddress.hasTalked(route.path)
    ? null
    : pageAddress.addressFor(route.path)
  pageAddress.markSeen(route.path)

  // After the render: on arrival the incoming view sets its context in it, and
  // whether this page keeps anything is read from that context.
  await nextTick()
  if (opts.focus) inputTextarea.value?.focus()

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

    // Convert history to messages (filter out system messages)
    messages.value = history
      .filter((msg: any) => msg.role !== 'system')
      .map((msg: any, index: number) => ({
        id: index,
        role: msg.role,
        content: msg.content
      }))

    messageIdCounter = messages.value.length

    // Scroll to bottom
    await nextTick()
    scrollToBottom()

  } catch (error) {
    console.error('[ChatOverlay] Error loading chat history:', error)
    // Don't show error to user - just start with empty chat
  }
}

async function sendMessage() {
  if (!canSend.value) return

  // From here on this page HAS a conversation, and its address stops coming up
  // by itself. It stays reachable through the arrow in the head.
  pageAddress.markTalked(route.path)

  // Spend this gesture on opening the ear. The answer arrives seconds later,
  // long after the click, and by then the browser would refuse to sound it.
  primeSpeech()

  const userMessage = inputMessage.value.trim()
  draftRestoredNotice.value = ''
  inputMessage.value = ''

  // The conversation before this message. The backend appends `message` as
  // the last user turn itself; taken after the push below, the message went
  // out twice and the model read it joined to itself.
  const historyForBackend = messages.value.filter(msg => !msg.refused).map(msg => ({
    role: msg.role,
    content: msg.content
  }))

  // Add user message to UI (show original message only)
  const sentId = messageIdCounter++
  messages.value.push({
    id: sentId,
    role: 'user',
    content: userMessage
  })

  // Enter waiting state first so the .message.loading bubble (.wait-ring) is scrolled into full view
  isLoading.value = true
  await nextTick()
  scrollToBottom()

  try {
    // Send draft_context as separate field (not embedded in message)
    // Backend uses it for system prompt but does NOT save it to exports/
    const data = await chatTurn('/api/chat/stream', {
      message: userMessage,  // Original message without context prefix
      // Not on a page that keeps nothing: run_id is what makes the backend
      // write this conversation into exports/<run>/chat_history.json, and the
      // id here would be a leftover from an earlier page in the same visit.
      run_id: conversationRunId.value ?? undefined,
      // What this page has made, as a listing — not as a picture. Until
      // 2026-08-23 the run's image travelled with EVERY message here: ten
      // questions about one picture cost ten transfers of it, or ten local
      // readings where the model cannot see, whether or not a single one of
      // them was about what the picture shows. The look is a tool now
      // (view_run), and the conversation reaches for it when it needs it.
      surface_media: surfaceMedia.value,
      may_open_media: true,
      draft_context: draftContextString.value || undefined,  // Always send current page state
      history: historyForBackend,
      language: locale.value,
    }, { runOwner: nextHelpRun() })

    const assistantReply = data.reply
    const assistantThinking = data.thinking || null

    // Add assistant response to UI
    const replyId = messageIdCounter++
    messages.value.push({
      id: replyId,
      role: 'assistant',
      content: assistantReply,
      thinking: assistantThinking
    })
    // The speech keys are one space for the whole platform, and Together keys
    // its turns by message index from the same small numbers. A numeric key
    // here let Help's voice drive the words standing on Together.
    if (voiceAvailable.value) void speak(assistantReply, locale.value, `help:${replyId}`)

    // Scroll to bottom
    await nextTick()
    scrollToBottom()

  } catch (error) {
    console.error('[ChatOverlay] Error sending message:', error)

    // A refusal is explained by the safety window, which is this conversation:
    // the block message reaches it through the store, as every surface's does.
    // A message the intake refused is not sent again as history.
    const block = reportRefusal(error)
    if (block) {
      if (block.checkpoint === 'intake' && block.field === 'message') {
        const sent = messages.value.find(m => m.id === sentId)
        if (sent) sent.refused = true
      }
      return
    }

    const isServerStreamErr = !!error && typeof error === 'object' && (error as { name?: string }).name === 'ChatStreamError'
    if (!isServerStreamErr) {
      markRunInterrupted()
      const idx = messages.value.findIndex(m => m.id === sentId)
      if (idx >= 0) messages.value.splice(idx, 1)
      if (!inputMessage.value.trim()) inputMessage.value = userMessage
      draftRestoredNotice.value = t('llmStatus.draftRestored')
      return
    }
    // Add error message for explicit server-side error payloads
    messages.value.push({
      id: messageIdCounter++,
      role: 'assistant',
      content: t('trashy.sendError')
    })

    await nextTick()
    scrollToBottom()
  } finally {
    isLoading.value = false
    // Re-focus input after response
    await nextTick()
    inputTextarea.value?.focus()
  }
}

function scrollToBottom() {
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

// Watch for session changes - clear messages if session changes
watch(
  () => currentSession.value.runId,
  async (newRunId, oldRunId) => {
    // If run_id changed (and not just initialized), reload history.
    // NOT while something is being said: on a board a run finishes beside an
    // open conversation, and reloading would replace what is on screen with
    // that run's history — which for a fresh run is empty. The next opening
    // picks it up.
    if (newRunId !== oldRunId && isExpanded.value) {
      if (newRunId) {
        if (messages.value.length > 0) return
        if (conversationRunId.value) await loadChatHistory()
      } else {
        // Session cleared
        messages.value = []
        messageIdCounter = 0
      }
    }
  }
)

// Watch for safety block events — auto-expand Träshy and explain
watch(
  () => safetyStore.pendingBlock,
  async (block) => {
    if (!block) return

    const event = safetyStore.consume()
    if (!event) return


    // Build pedagogical explanation based on block type
    let explanation: string
    const reason = event.block?.reason || ''

    // Which block this is — the same reading every surface uses
    // (composables/useGenerationStream.ts). What the image AI said it saw is
    // added here, because only this conversation has room for it.
    const blockKey = safetyBlockKeyForEvent({
      block: event.block,
      operational: event.operational,
      generated: event.generated,
      uploadFailed: event.uploadFailed,
    })
    explanation = t(blockKey)
    if (event.vlmDescription && (blockKey === 'safetyBlocked.inputImage' || blockKey === 'safetyBlocked.vlm')) {
      explanation += `\n\n*${t('safetyBlocked.vlmSaw')}: "${event.vlmDescription}"*`
    }

    // While the check is unreachable it fails on every blur, every dropped file
    // and every second field. The same sentence stacked ten times reports a
    // fault of the platform as an insistence about the reader, so a repeat of a
    // standing operational message is not written twice — but only the WRITING
    // is dropped. A closed panel opens again either way: material was taken off
    // the surface again, and on the workshop board this window is the only
    // thing that says so at all.
    const standing = messages.value[messages.value.length - 1]
    const repeat = event.operational
      && standing?.role === 'assistant'
      && standing.content === explanation

    // Detect if this is an age-appropriate block (kids/youth)
    const isAgeBlock = reason.includes('Kids-Filter') || reason.includes('Kinder-Schutzfilter')
      || reason.includes('Youth-Filter') || reason.includes('Jugendschutzfilter')

    // A blocked upload is explained HERE and nowhere else on the platform — the
    // workshop reports its own image blocks into this store (views/resona.vue)
    // and shows nothing itself. Suppressed, a child would have their picture
    // refused in silence.
    if (!isExpanded.value) {
      isExpanded.value = true
      await nextTick()
    }
    if (repeat) {
      // Nothing new to write, but this IS a new refusal: the panel may have
      // been reopened onto an older line, and the sentence that belongs to what
      // just happened is the last one.
      await nextTick()
      scrollToBottom()
      return
    }

    // Add assistant message with explanation
    messages.value.push({
      id: messageIdCounter++,
      role: 'assistant',
      content: explanation
    })

    await nextTick()
    scrollToBottom()

    // For age-appropriate blocks: generate a creative alternative suggestion
    const userInput = pageContextStore.pageContent.inputText
    if (isAgeBlock && userInput) {
      await generateSafetySuggestion(userInput, reason)
    }
  }
)

/**
 * Generate a creative alternative suggestion via LLM when a kids/youth safety block occurs.
 * Two-step: immediately shows a loading message, then replaces it with the LLM response.
 */
async function generateSafetySuggestion(userInput: string, blockReason: string) {
  // Step 1: Show loading message immediately
  const loadingId = messageIdCounter++
  messages.value.push({
    id: loadingId,
    role: 'assistant',
    content: t('safetyBlocked.suggestionLoading')
  })

  await nextTick()
  scrollToBottom()

  try {
    // Step 2: Call /api/chat WITHOUT run_id (general mode, no history persistence)
    const suggestionPrompt = `The user tried to generate an image with this prompt: "${userInput}"
This was blocked by a safety filter (reason: ${blockReason}).
Suggest ONE creative alternative prompt that keeps the user's core idea but avoids the problematic aspect. Be brief (1-2 sentences). Do NOT reveal what was blocked or why. Just offer the alternative as a friendly suggestion. Respond in the language of the user's prompt.`

    const data = await chatTurn('/api/chat/stream', {
      message: suggestionPrompt
    }, { runOwner: nextHelpRun() })

    // Replace loading message in-place
    const msg = messages.value.find(m => m.id === loadingId)
    if (msg) {
      msg.content = data.reply
    }
  } catch (error) {
    console.error('[ChatOverlay] Error generating safety suggestion:', error)

    // Replace loading message with error, or with the refusal: the block that
    // started this has been explained already, so this one is only said.
    const msg = messages.value.find(m => m.id === loadingId)
    if (msg) {
      const refusal = refusalKeyOf(error)
      msg.content = refusal ? t(refusal) : t('safetyBlocked.suggestionError')
    }
  }

  await nextTick()
  scrollToBottom()
}

// Watch for VLM analysis events (safe images) — add context without auto-expanding
watch(
  () => safetyStore.pendingAnalysis,
  async (analysis) => {
    if (!analysis) return

    const event = safetyStore.consumeAnalysis()
    if (!event || !event.description) return
    // Add as quiet context message (no auto-expand)
    messages.value.push({
      id: messageIdCounter++,
      role: 'assistant',
      content: `*${t('safetyBlocked.vlmSaw')}: "${event.description}"*`
    })

    if (isExpanded.value) {
      await nextTick()
      scrollToBottom()
    }
  }
)

// Watch for image analysis events — expand Träshy, call /api/chat with image, show result
watch(
  () => analysisEventStore.pendingReflection,
  async (pending) => {
    if (!pending) return

    const event = analysisEventStore.consume()
    if (!event || !event.runId) return


    // Auto-expand Träshy
    if (!isExpanded.value) {
      isExpanded.value = true
      await nextTick()
    }

    // Show loading
    const loadingId = messageIdCounter++
    messages.value.push({
      id: loadingId,
      role: 'assistant',
      content: t('trashy.analysisReflectionLoading')
    })
    await nextTick()
    scrollToBottom()

    try {
      // Build process-oriented prompt using page context
      const userInput = pageContextStore.pageContent.inputText
        || pageContextStore.pageContent.contextPrompt
        || ''
      const prompt = buildImageAnalysisPrompt(userInput, uiModeStore.mode)

      const data = await chatTurn('/api/chat/stream', {
        message: prompt,
        image_path: event.runId,
        draft_context: draftContextString.value || undefined,
        language: locale.value,
      }, { runOwner: nextHelpRun() })

      const msg = messages.value.find(m => m.id === loadingId)
      if (msg) {
        msg.content = data.reply || t('trashy.analysisReflectionError')
      }
    } catch (error) {
      console.error('[ChatOverlay] Image analysis failed:', error)
      const msg = messages.value.find(m => m.id === loadingId)
      if (msg) {
        const refusal = refusalKeyOf(error)
        msg.content = refusal ? t(refusal) : t('trashy.analysisReflectionError')
      }
    }

    await nextTick()
    scrollToBottom()
  }
)

function buildImageAnalysisPrompt(userInput: string, mode: string): string {
  const formatRule = 'CRITICAL: Your response is shown directly to the user. Start with the first sentence of your analysis. FORBIDDEN: "Okay", "Let me", "I need to", thinking out loud, meta-commentary, restating the task.'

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
.chat-overlay {
  position: fixed;
  z-index: 10000;
}

/* Smooth movement with slight overshoot for organic feel, once the mask has
   stood somewhere. */
.chat-overlay.gliding {
  transition: left 0.6s cubic-bezier(0.34, 1.56, 0.64, 1),
              right 0.6s cubic-bezier(0.34, 1.56, 0.64, 1),
              top 0.6s cubic-bezier(0.34, 1.56, 0.64, 1),
              bottom 0.6s cubic-bezier(0.34, 1.56, 0.64, 1);
}

/* Collapsed State. The button shrink-wraps the figure, which sizes itself from
   the iconSize prop; the idle movement belongs to the figure now. */
.chat-toggle-icon {
  background: transparent;
  border: none;
  box-shadow: none;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0;
}

/* Under the icon when the icon is at the top of the screen. Same lean, mirrored
   so it still reads as held rather than dropped. */
.trashy-sign.below {
  bottom: auto;
  top: calc(100% + 6px);
  transform-origin: top center;
  animation-name: trashy-sign-wave-below;
}
@keyframes trashy-sign-wave-below {
  0%, 100% { transform: translateX(calc(-50% + var(--sign-shift, 0px))) rotate(4deg); }
  50% { transform: translateX(calc(-50% + var(--sign-shift, 0px))) rotate(-2deg); }
}

/* Held up, not pinned to a corner: it sits above Träshy and leans, so it reads
   as something being offered rather than a button the page grew. */
.trashy-sign {
  position: absolute;
  bottom: calc(100% + 6px);
  left: 50%;
  transform: translateX(calc(-50% + var(--sign-shift, 0px))) rotate(-4deg);
  transform-origin: bottom center;
  white-space: nowrap;
  padding: 0.3rem 0.7rem;
  border-radius: 6px;
  border: 1px solid #7a6a3a;
  background: #2a2418;
  color: #e8dfc6;
  font-size: 0.82rem;
  cursor: pointer;
  animation: trashy-sign-wave 3.6s ease-in-out infinite;
}
.trashy-sign:hover { background: #3a3222; border-color: #a08a4a; }
@keyframes trashy-sign-wave {
  0%, 100% { transform: translateX(calc(-50% + var(--sign-shift, 0px))) rotate(-4deg); }
  50% { transform: translateX(calc(-50% + var(--sign-shift, 0px))) rotate(2deg); }
}

.chat-toggle-icon:hover {
  transform: scale(1.1);
}

.chat-toggle-icon.is-dragging {
  cursor: grabbing;
  transform: scale(1.05);
}

/* The idle drift settles under the pointer and stops entirely while the figure
   is carried — a figure that keeps drifting under the cursor reads as fighting
   it. The movement lives inside FigureMask now, so reaching it takes :deep().
   Scoped to `is-idle` on purpose: the waiting ring says something is being
   computed, and freezing that because a pointer went past would make the sign
   say something untrue. */
.chat-toggle-icon:hover :deep(.figure-mask.is-idle) {
  animation-play-state: paused;
}

.chat-toggle-icon.is-dragging :deep(.figure-mask.is-idle) {
  animation: none;
}

/* The conversation, placed against the mask: absolute inside the overlay box,
   which IS the mask's box, with its offset written by panelOffset. It therefore
   moves with the mask by construction — the drag moves one element, and there
   is no frame in which the two are apart. Dimensions and offset both come from
   the :style binding. */
.chat-window {
  position: absolute;
  background: var(--surface-2);
  border-radius: 12px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.6);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  border: 1px solid var(--surface-4);
}

/* Resize handles at corners */
.resize-handle {
  position: absolute;
  width: 14px;
  height: 14px;
  z-index: 10;
}
.resize-nw { top: 0; left: 0; cursor: nwse-resize; }
.resize-ne { top: 0; right: 0; cursor: nesw-resize; }
.resize-sw { bottom: 0; left: 0; cursor: nesw-resize; }
.resize-se { bottom: 0; right: 0; cursor: nwse-resize; }

/* Header */
.chat-header {
  background: var(--surface-2);
  cursor: move;
  user-select: none;
  padding: 1rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  color: var(--figure-tint, #5c8cb0);
  position: relative;
  border-bottom: 2px solid var(--figure-tint, #5c8cb0);
}

.chat-title {
  font-weight: 700;
  font-size: 1.1rem;
  color: var(--figure-tint, #5c8cb0);
  text-shadow: none;
  flex-shrink: 0;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-shrink: 0;
}


/* The address handle. Quieter than the close button beside it: it turns
   something over, it does not end anything. */
.address-handle {
  background: none;
  border: none;
  color: var(--figure-tint, #5c8cb0);
  font-size: 1rem;
  line-height: 1;
  cursor: pointer;
  padding: 0;
  width: 24px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 4px;
  opacity: 0.75;
  transition: opacity 0.2s ease, background 0.2s ease;
}

.address-handle:hover {
  opacity: 1;
  background: rgb(var(--surface-4-rgb) / 0.6);
}

.close-button {
  background: none;
  border: none;
  color: white;
  font-size: 1.8rem;
  cursor: pointer;
  padding: 0;
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 4px;
  transition: background 0.2s ease;
}

.close-button:hover {
  background: #E79EAF;
}

/* Messages Container */
.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  background: var(--bg-base);
}

/* Scrollbar styling */
.chat-messages::-webkit-scrollbar {
  width: 8px;
}

.chat-messages::-webkit-scrollbar-track {
  background: var(--surface-2);
}

.chat-messages::-webkit-scrollbar-thumb {
  background: var(--surface-4);
  border-radius: 4px;
}

.chat-messages::-webkit-scrollbar-thumb:hover {
  background: var(--surface-4);
}

/* Message Bubbles */
.message {
  display: flex;
  max-width: 85%;
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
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
  padding: 0.75rem 1rem;
  border-radius: 12px;
  font-size: 0.9rem;
  line-height: 1.4;
  word-wrap: break-word;
  white-space: pre-wrap;
}

/* The inference process, collapsible inside the message bubble. What a model sends
   alongside its answer -- not a thought, and not named as one. */
.thinking-toggle {
  display: flex;
  align-items: center;
  gap: 4px;
  cursor: pointer;
  margin-bottom: 0.4rem;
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
  transition: color 0.15s;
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
  color: white;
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

/* The page's own address. Everything here exists to keep it from reading as a
   reply: no bubble, no bubble colour, the full width of the panel instead of a
   message's 85%, and the page's agent colour down its side — the same
   --figure-tint the mask outside this panel is painted in, inherited from the
   app root, so the block is visibly the page speaking and not the conversation.
   It is a button because clicking it turns it back into the greeting; the words
   it carries are its accessible name. */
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
  font-size: 0.86rem;
  line-height: 1.5;
  text-align: start;
  cursor: pointer;
  animation: fadeIn 0.3s ease;
}

.page-address:hover {
  color: #e6e1d6;
}

.address-halves {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

/* The one visible sign that there is a state here — the same two glyphs the
   thinking disclosure in this panel already turns over. */
.address-arrow {
  flex-shrink: 0;
  font-size: 0.7rem;
  font-style: normal;
  line-height: 1.9;
  color: #666;
}

/* The way back to the address, riding on the line the panel has always opened
   with. Bare on purpose: how it looks is the greeting's business. */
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

/* Loading State */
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
  font-size: 0.85rem;
}

.chat-draft-restored {
  font-size: 0.82rem;
  line-height: 1.4;
  color: #ef9a9a;
  padding: 0.25rem 0.2rem 0;
}

/* Input Container */
.chat-input-container {
  padding: 1rem;
  background: var(--surface-2);
  border-top: 1px solid var(--surface-4);
  display: flex;
  gap: 0.5rem;
  align-items: flex-end;
}

.chat-input-container textarea {
  flex: 1;
  background: var(--bg-base);
  border: 1px solid var(--surface-4);
  border-radius: 8px;
  padding: 0.75rem;
  color: white;
  font-family: inherit;
  font-size: 0.9rem;
  resize: none;
  max-height: 80px;
  transition: border-color 0.2s ease;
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
  width: 40px;
  height: 40px;
  background: var(--figure-tint, #5c8cb0);
  border: none;
  border-radius: 8px;
  color: white;
  font-size: 1.2rem;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s ease;
  flex-shrink: 0;
}

.send-button:hover:not(:disabled) {
  background: #E79EAF;
  transform: translateY(-2px);
}

.send-button:disabled {
  background: var(--surface-4);
  color: #666;
  cursor: not-allowed;
  transform: none;
}

/* No width rule for narrow screens here. The panel's width and height are
   written inline by panelSize, and an inline style outranks a stylesheet rule —
   a media query for them could never have taken effect. Fitting the viewport is
   done where the numbers are, in panelSize. */
</style>
