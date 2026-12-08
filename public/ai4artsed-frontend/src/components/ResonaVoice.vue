<!--
  ResonaVoice — the shared, pure-presentation "voice". The DUMB piece: no API,
  no markers, no store. Consumers today: Together (views/resona.vue) and
  Contesting (views/ai_persona.vue); Träshy adopts it later.

  Paradigm, "am Objekt gesprochen":
    - Only the ACTIVE TURN is on screen: Resona's latest utterance, with the
      user's answer standing beneath it. Both STAND the whole turn.
    - And of that turn, ONE PARAGRAPH. When the next paragraph is spoken, the
      one before it is gone — not scrolled away, not folded up, not there. One
      listens and reads along and is present, instead of treating the machine
      as a text archive that makes one's own memory and thinking unnecessary:
      a counterpart, and a withdrawal. The
      model is told the same, so a paragraph is written as one: two to four
      sentences.
    - On Together the paragraphs can be stepped through (`stepParagraphs`,
      since 2026-11-29). With a voice the paragraph follows the voice
      as everywhere. Without one (switched off, refused by the browser, cut
      differently, or ended) there is no reading clock: the paragraph stands,
      and a turn of several paragraphs carries a stepper (‹ 1 / N ›) beside
      the lift button, until the next turn replaces it. Contesting keeps the
      reading clock.
    - The words sit AT the object they are about (a fine thread to it), and track
      it under pan/zoom (screen-space getBoundingClientRect, transform-aware).
      With no object they stand at a parent-chosen free point ON the board
      (`spot`, a world point converted to screen) — situated in the scene, they
      pan and zoom with it either way. Never glued to the glass.
    - The NEXT turn REPLACES the block in place: the new content fades in while
      the pair it replaces fades off over it, so exactly two dialog texts stand
      and the screen never carries a third. "Ephemeral" = replaced-not-
      accumulated — still NEVER a bottom column that rolls up and fades. The
      fade belongs to the replacement and to nothing else: no timer, no
      fade-by-age, no dissolve show.
    - The two sides are set to opposite edges of the turn: the agent's words to
      the right, the human's line to the left. Aligned INSIDE the block, not
      pinned to the screen — the pair stands at the object it is about, and a
      line pulled to the glass would tear the thread off it.
    - Resona's words arrive SENTENCE BY SENTENCE, through the shared voice
      engine (@/lib/voiceText, @/assets/voiceText.css): standing sans
      entities in the AGENT'S colour (--figure-tint, the pigment its mask
      carries on this page), a per-grapheme entrance, air between them. The
      human's line answers in white — the one writing here that is no agent's. That treatment is
      the same wherever the platform speaks; the engine decides how the words
      READ, this component alone decides where they stand.
    - Where the acoustic voice speaks, the
      sentences no longer keep a rhythm of their own: each one enters at the
      instant its piece begins to SOUND, so what stands is what is being heard,
      and its characters are spread over the measured length of that piece, so
      that the reading and the hearing END together rather than irritating each
      other. Not word by word — the voice model predicts one duration for a
      whole sentence and decodes it in one piece, so there is no word to align
      to; the sentence is the unit that can be honestly matched.
      The cut into sentences is then the audio's own and is handed in by the
      parent (`coupling.segment`) — only the same cut makes sentence i and
      piece i the same thing. Here the words WAIT for the voice and never run
      ahead of it. What lets the rest of a turn stand is the voice having
      ENDED — refused by the browser, a clip that could not be had, stopped by
      the human, or spoken through to its last piece — and the voice being
      switched off in the main menu.

  Positioning and the sentence DOM are IMPERATIVE (direct style/attribute
  writes, nodes built by hand), kept off Vue's reactive path on purpose: a
  reactive re-render would interrupt the entrance halfway through and pile up
  stale nodes.

  Contract:
    - Props IN:  trail (read-only render-copy of the utterances),
                 streamingId (which line is being spoken; the entrance is
                 paced by the engine, so `cadence` no longer does anything),
                 speak (idle | listening | speaking | blocked),
                 anchors [{id, getRect(), label}] (Faden targets = object boxes),
                 spot() (screen point of the board-situated resting place),
                 coupling (the sounding voice, where the words follow one),
                 stepParagraphs (no reading clock; the paragraphs of a turn
                 are stepped through by hand where no voice leads).
    - Emits:     lift (human pulls Resona's line out to keep it), revealDone.

  Two hard rules this component obeys:
    1) Ephemeral = ONLY the voice. The lift button and the paragraph stepper
       carry pointer-events; the standing words do not — clickable/persistent
       things live in the parent.
    2) Ephemeral = visual only. We never mutate the trail.

  NO PRESENCE IS DRAWN HERE. A page carries exactly one agent and
  one mask for it, and that mask stands in the app-level overlay
  (components/ChatOverlay.vue), tinted for this page and fed this surface's own
  state through stores/pageFigure. A shape of this component's own would be a
  second agent standing beside the first one. The flowing circle that used to
  stand here is gone with that.

  `sounding` says whether the acoustic voice is audible right now; that is a
  different thing from `speak`, which describes the turn.
-->
<template>
  <div ref="rootRef" class="resona-voice" :class="{ flow: props.flow, 'sheet-hidden': props.flow && props.sheetHidden }">
    <!-- Faden: one thread from Resona's line to the object it speaks about.
         Its `d` is written imperatively (empty when there is no object). -->
    <svg v-if="!props.flow" class="faden-layer" aria-hidden="true">
      <path ref="fadenPathEl" class="faden" d="" />
    </svg>

    <!-- The active turn — one persistent box; only its inner body is re-keyed so
         a new turn fades in and replaces the old. -->
    <div
      ref="turnEl"
      class="turn"
      :class="{ anchored: isAnchored, listening: speak === 'listening' }"
    >
      <!-- The pair that has just been replaced, on its way out. Two dialog
           texts stand at a time and no more: this is a plain-text copy of what
           stood a moment ago, put up unanimated and faded off. It carries no
           ref and no per-character DOM — that belongs to the imperative render
           below and goes with the keyed body — and it is absolute, so the
           arriving turn is never pushed down by what is leaving. -->
      <div v-if="leaving && !props.flow" class="turn-body turn-leaving" aria-hidden="true">
        <div v-if="leaving.answer && leaving.answerAbove" class="turn-answer above">{{ leaving.answer }}</div>
        <div v-if="leaving.sentences.length" class="turn-said">
          <!-- Held at the height the live stack had, so a paragraph that was
               cut at its foot does not spill over the open line while it
               fades. -->
          <div class="sent-stack" :style="leaving.cap !== undefined ? { maxHeight: `${leaving.cap}px` } : undefined">
            <div v-for="(line, i) in leaving.sentences" :key="i"
                 :class="['voice-sent', { withdrawn: leaving.struck }]">{{ line }}</div>
          </div>
        </div>
        <div v-if="leaving.answer && !leaving.answerAbove" class="turn-answer">{{ leaving.answer }}</div>
      </div>

      <!-- What has been said stands only once there is something said. The
           column around it stands always, because it carries the open line. -->
      <div
        v-if="props.flow && (said || isFirstTurnPending || speak === 'listening')"
        v-show="!props.sheetHidden"
        class="turn-body flow-exchange-body"
        :key="said ? said.id : 'pending'"
      >
        <div
          v-if="answer || showSheetHeadActions"
          class="sheet-head"
        >
          <div
            v-if="answer"
            class="turn-answer sheet-user-words"
            :class="{
              settling: settlingId !== null && answer.id === settlingId,
              expanded: userExpanded,
              expandable: answer.text.length > 140 || answer.text.includes('\n'),
            }"
            @click="toggleUserExpanded"
          >{{ answer.text }}</div>
          <div
            v-if="showSheetHeadActions && said"
            class="sheet-head-actions agent-foot-actions"
          >
            <button
              v-if="said.liftable && said.id !== streamingId && !flowRevealing"
              class="lift-btn"
              @click="emit('lift', said)"
            >{{ liftLabel }}</button>
            <SpeakButton
              v-if="canReplay && (sounding || preparing || blocked || (said.id !== streamingId && !flowRevealing))"
              :sounding="sounding"
              :waiting="preparing"
              :blocked="blocked"
              :label="blocked ? tapLabel : replayLabel"
              @press="emit('replay', said)"
            />
          </div>
        </div>

        <div class="sheet-body-wrap">
          <div
            ref="sheetScrollerEl"
            class="sheet-scroller"
            :class="{
              'fade-top': sheetOverflows && canScrollUp && !canScrollDown,
              'fade-bottom': sheetOverflows && !canScrollUp && canScrollDown,
              'fade-both': sheetOverflows && canScrollUp && canScrollDown,
            }"
            @scroll.passive="onSheetScroll"
            @wheel.passive="onUserScrollIntent"
            @touchmove.passive="onUserScrollIntent"
            @keydown="onScrollerKeydown"
          >
            <div v-if="said" class="turn-said">
              <div ref="sentStackEl" class="sent-stack"></div>
            </div>
            <TurnStepList
              v-if="speak === 'listening' && (!said || !said.text.trim()) && statusSteps.length"
              class="turn-steps-note"
              role="status"
              aria-live="polite"
              aria-atomic="false"
              aria-relevant="additions text"
              :rows="statusSteps"
            />
            <div
              v-else-if="speak === 'listening' && (!said || !said.text.trim())"
              class="turn-phase-note"
              role="status"
              aria-live="polite"
            >
              <span class="wait-ring turn-wait-ring" aria-hidden="true"></span>
              <span v-if="statusNote" class="turn-phase-label">{{ statusNote }}</span>
            </div>
          </div>
          <div v-if="sheetOverflows" class="sheet-scroll-rail" aria-hidden="true">
            <span
              class="sheet-scroll-thumb"
              :style="{ height: `${thumbHeightPct}%`, top: `${thumbTopPct}%` }"
            ></span>
          </div>
        </div>
      </div>

      <div
        v-else-if="said || isFirstTurnPending || speak === 'listening'"
        class="turn-body"
        :key="said ? said.id : 'pending'"
      >
        <!-- The human's line of this exchange, in the order it was spoken: the
             question above the words it brought about, a line written since
             below them. -->
        <div
          v-if="answer && answerAbove"
          class="turn-answer above"
          :class="{ settling: settlingId !== null && answer.id === settlingId }"
        >{{ answer.text }}</div>

        <div v-if="said" class="turn-said">
          <!-- The sentences are built and revealed by hand (see
               renderSentences); Vue only owns the empty ground they stand
               on. No caret: the entrance itself is the liveness, and a
               caret would mime someone typing at a remote call. -->
          <div ref="sentStackEl" class="sent-stack"></div>
          <!-- The paragraphs of this turn, stepped through by hand. Only where
               no voice leads them and the turn has more than one. -->
          <span
            v-if="!props.flow && stepParagraphs && paraCount > 1 && said.id !== streamingId && !voiceLeading"
            class="para-stepper"
            role="group"
          >
            <button
              type="button"
              class="para-step-btn"
              :disabled="activePara <= 0"
              :aria-label="prevParagraphLabel"
              :title="prevParagraphLabel"
              @click="stepPara(-1)"
            >‹</button>
            <span class="para-step-count">{{ activePara + 1 }} / {{ paraCount }}</span>
            <button
              type="button"
              class="para-step-btn"
              :disabled="activePara >= paraCount - 1"
              :aria-label="nextParagraphLabel"
              :title="nextParagraphLabel"
              @click="stepPara(1)"
            >›</button>
          </span>
          <button
            v-if="said.liftable && said.id !== streamingId && !flowRevealing"
            class="lift-btn"
            @click="emit('lift', said)"
          >{{ liftLabel }}</button>
          <SpeakButton
            v-if="canReplay && said.id !== streamingId && !flowRevealing"
            :sounding="sounding"
            :waiting="preparing"
            :blocked="blocked"
            :label="blocked ? tapLabel : replayLabel"
            @press="emit('replay', said)"
          />
        </div>

        <!-- What the human wrote always stands. -->
        <div
          v-if="answer && !answerAbove"
          class="turn-answer"
          :class="{ settling: settlingId !== null && answer.id === settlingId }"
        >{{ answer.text }}</div>

        <TurnStepList
          v-if="speak === 'listening' && (!said || !said.text.trim()) && statusSteps.length"
          class="turn-steps-note"
          role="status"
          aria-live="polite"
          aria-atomic="false"
          aria-relevant="additions text"
          :rows="statusSteps"
        />
        <div
          v-else-if="speak === 'listening' && (!said || !said.text.trim())"
          class="turn-phase-note"
          role="status"
          aria-live="polite"
        >
          <span class="wait-ring turn-wait-ring" aria-hidden="true"></span>
          <span v-if="statusNote" class="turn-phase-label">{{ statusNote }}</span>
        </div>
      </div>

      <div
        v-if="props.preTurnWaiting && speak === 'listening' && (props.sheetHidden || (said && said.text.trim()))"
        class="turn-phase-note pre-turn-wait"
        role="status"
        aria-live="polite"
      >
        <span class="wait-ring turn-wait-ring" aria-hidden="true"></span>
        <span v-if="statusNote" class="turn-phase-label">{{ statusNote }}</span>
      </div>

      <div v-if="errorNote" class="turn-error-note" role="alert">{{ errorNote }}</div>

      <!-- The line being written right now. It stands OUTSIDE the keyed body,
           because the body is rebuilt with every turn and the caret may not be
           torn out from under someone mid-word — and it stands directly under
           the agent's words, flush left, because it IS the human's line of this
           exchange, before it is sent. -->
      <div
        ref="writeLineEl"
        class="turn-writing"
        :class="{ 'has-exchange': props.flow && !!(props.sheetHidden || said || isFirstTurnPending || speak === 'listening') }"
        v-show="props.flow || !((flowRevealing || speak !== 'idle') && lineEmpty)"
        @focusin="lineFocused = true"
        @focusout="lineFocused = false"
      >
        <div class="write-line-anchor">
          <!-- A caret standing in an empty line, before anybody has touched it:
               it says that one may simply begin. The browser draws its own only
               once the line has the focus, and until then nothing on the surface
               said where writing happens. It goes as soon as the line is focused
               (the real caret takes over, in the same place) or written in. -->
          <span v-if="lineEmpty && !lineFocused && (props.sheetHidden || (!flowRevealing && speak === 'idle'))" class="write-caret" aria-hidden="true"></span>
          <slot name="speakline" />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import SpeakButton from '@/components/SpeakButton.vue'
import TurnStepList from '@/components/TurnStepList.vue'
import type { PromptStepRow } from '@/composables/usePromptPhaseText'
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import {
  buildVoiceSentence,
  revealVoiceSentence,
  settleVoiceSentence,
  splitVoiceSentences,
  voiceCharMode,
  flowSentenceSpanMs,
} from '@/lib/voiceText'
import '@/assets/voiceText.css'

export interface VoiceUtterance {
  id: string | number
  role: 'assistant' | 'user'
  text: string
  anchorId?: string
  liftable?: boolean
  /** Drafts this turn wrote and then took back, oldest first. They stand
   *  struck through above the version that replaced them; see
   *  .voice-sent.withdrawn in @/assets/voiceText.css. */
  withdrawn?: string[]
}
export interface VoiceAnchor {
  id: string
  getRect: () => DOMRect | null
  label?: string
}
export type SpeakState = 'idle' | 'listening' | 'speaking' | 'blocked'

/** The piece of an utterance that is sounding right now, numbered over the same
 *  pieces `VoiceCoupling.segment` returns. */
export interface VoicePiece {
  key: string | number
  index: number
  text: string
  /** How many pieces the utterance has; null while it is still being handed over. */
  total: number | null
  /** How long this piece sounds, measured on the clip; null when it cannot say. */
  durationMs: number | null
}
/**
 * The sounding voice, as far as the standing words need to know it: which piece
 * of which utterance is audible, which utterance has been asked for, is being
 * made, is sounding or is waiting for a tap, and how that voice cuts a text
 * into pieces.
 *
 * `askedKey` is the parent's own word and comes before all the others: the
 * speech may take until after this pass to know its own key, or never set one
 * at all, and by then the words would already be standing.
 *
 * Declared here and never imported from the speech composable: a surface with
 * no voice at all must be able to use this component, which is also why the
 * segmenter is handed IN rather than reached for.
 */
export interface VoiceCoupling {
  piece: VoicePiece | null
  askedKey: string | number | null
  pendingKey: string | number | null
  speakingKey: string | number | null
  blockedKey: string | number | null
  segment: (text: string) => string[]
}

const props = withDefaults(defineProps<{
  trail: VoiceUtterance[]
  streamingId?: string | number | null
  /** UNUSED since the words arrive sentence-wise: the entrance carries its own
   *  rhythm (see @/lib/voiceText). Kept so callers need not change. */
  cadence?: number
  speak?: SpeakState
  anchors?: VoiceAnchor[]
  liftLabel?: string
  zoom?: number
  sounding?: boolean
  canReplay?: boolean
  replayLabel?: string
  preparing?: boolean
  /** Synthesized, held back until a tap: the browser wants a human gesture. */
  blocked?: boolean
  tapLabel?: string
  /** Set only where the words follow a voice; null everywhere else, and then
   *  this component behaves exactly as it did before. Its fields are read at
   *  the moment they are needed, so a parent may hand in live accessors. */
  coupling?: VoiceCoupling | null
  /** The open line stands empty and can be written in: a caret is put up in it
   *  until somebody does. The host owns this — it is the host that holds the
   *  text of the line and knows whether the surface is busy. */
  lineEmpty?: boolean
  /** Where no voice leads, the paragraph stands without a reading clock and
   *  the paragraphs of the turn are stepped through by hand (Together,
   *  2026-11-29). Off, the reading clock moves the paragraphs (Contesting). */
  stepParagraphs?: boolean
  prevParagraphLabel?: string
  nextParagraphLabel?: string
  /** Standing in the host's own document flow (Together's lower speech zone):
   *  centered 68ch frameless reading sheet with soft edge fade and voice-led
   *  overflow glide above a permanently anchored foot writing line. */
  flow?: boolean
  /** Temporarily hides the active turn's reading sheet while an upper stage
   *  object is held open in full text, keeping the foot writing line active. */
  sheetHidden?: boolean
  humanRoleLabel?: string
  agentRoleLabel?: string
  /** Activity phase shown beside the canonical .wait-ring while waiting for inference. */
  statusNote?: string
  /** The turn's steps (`usePromptPhaseText().promptSteps`); where there are any,
   *  they stand at the reply spot in place of the wait ring and statusNote. */
  statusSteps?: PromptStepRow[]
  /** True while a turn waits before dispatch (e.g. pending table image intake),
   *  so the wait ring and statusNote remain visible even when a prior reply still stands. */
  preTurnWaiting?: boolean
  /** Connection-interruption notice shown above the restored draft line. */
  errorNote?: string
}>(), {
  streamingId: null,
  cadence: 46,
  speak: 'idle',
  anchors: () => [],
  spot: null,
  liftLabel: 'Reply → Note',
  zoom: 1,
  sounding: false,
  canReplay: false,
  replayLabel: 'hear this again',
  preparing: false,
  blocked: false,
  tapLabel: 'tap to hear it',
  coupling: null,
  lineEmpty: false,
  stepParagraphs: false,
  prevParagraphLabel: 'Previous paragraph',
  nextParagraphLabel: 'Next paragraph',
  flow: false,
  sheetHidden: false,
  humanRoleLabel: 'Own contribution',
  agentRoleLabel: 'Together',
  statusNote: '',
  statusSteps: () => [],
  errorNote: '',
})

const emit = defineEmits<{
  lift: [utterance: VoiceUtterance]
  revealDone: [id: string | number]
  replay: [utterance: VoiceUtterance]
}>()

const rootRef = ref<HTMLElement | null>(null)
const turnEl = ref<HTMLElement | null>(null)
const fadenPathEl = ref<SVGPathElement | null>(null)
const sentStackEl = ref<HTMLElement | null>(null)
const sheetScrollerEl = ref<HTMLElement | null>(null)
const writeLineEl = ref<HTMLElement | null>(null)
const userExpanded = ref(false)
const sheetOverflows = ref(false)
const canScrollUp = ref(false)
const canScrollDown = ref(false)
const thumbHeightPct = ref(100)
const thumbTopPct = ref(0)
let userTookScroll = false
let programmaticScrollUntil = 0
let sheetResizeObserver: ResizeObserver | null = null

function markProgrammaticScroll(ms = 420) {
  programmaticScrollUntil = (typeof performance !== 'undefined' ? performance.now() : Date.now()) + ms
}

function isProgrammaticScrollActive(): boolean {
  const now = typeof performance !== 'undefined' ? performance.now() : Date.now()
  return now < programmaticScrollUntil
}

function toggleUserExpanded() {
  userExpanded.value = !userExpanded.value
  requestAnimationFrame(updateSheetScrollMetrics)
}

function updateSheetScrollMetrics() {
  const el = sheetScrollerEl.value
  if (!el || !props.flow) {
    sheetOverflows.value = false
    canScrollUp.value = false
    canScrollDown.value = false
    return
  }
  const sh = el.scrollHeight
  const ch = el.clientHeight
  const st = el.scrollTop
  const maxScroll = Math.max(0, sh - ch)
  const overflows = maxScroll > 2 && ch > 0
  sheetOverflows.value = overflows
  if (!overflows) {
    canScrollUp.value = false
    canScrollDown.value = false
    thumbHeightPct.value = 100
    thumbTopPct.value = 0
    return
  }
  canScrollUp.value = st > 3
  canScrollDown.value = st < maxScroll - 3
  const hPct = Math.max(12, Math.min(92, (ch / sh) * 100))
  thumbHeightPct.value = Math.round(hPct * 10) / 10
  const ratio = maxScroll > 0 ? Math.min(1, Math.max(0, st / maxScroll)) : 0
  thumbTopPct.value = Math.round(ratio * (100 - hPct) * 10) / 10
}

function onUserScrollIntent() {
  if (!props.flow) return
  programmaticScrollUntil = 0
  userTookScroll = true
}

function onScrollerKeydown(e: KeyboardEvent) {
  if (!props.flow) return
  if (['ArrowUp', 'ArrowDown', 'PageUp', 'PageDown', 'Home', 'End', ' '].includes(e.key)) {
    programmaticScrollUntil = 0
    userTookScroll = true
  }
}

function onSheetScroll() {
  if (!props.flow) return
  if (!isProgrammaticScrollActive()) {
    const el = sheetScrollerEl.value
    if (el && el.scrollTop < el.scrollHeight - el.clientHeight - 8) {
      userTookScroll = true
    }
  }
  updateSheetScrollMetrics()
}

function followActiveSentenceInSheet(sentenceIndex?: number) {
  const el = sheetScrollerEl.value
  if (!el || !props.flow) return
  if (userTookScroll) {
    updateSheetScrollMetrics()
    return
  }
  const maxScroll = el.scrollHeight - el.clientHeight
  if (maxScroll <= 2) {
    updateSheetScrollMetrics()
    return
  }
  let targetTop = maxScroll
  if (sentenceIndex !== undefined && sentStackEl.value) {
    const sents = sentStackEl.value.querySelectorAll<HTMLElement>('.voice-sent')
    const activeSent = sents[sentenceIndex]
    if (activeSent) {
      const scrollerRect = el.getBoundingClientRect()
      const sentRect = activeSent.getBoundingClientRect()
      if (scrollerRect.height > 0 && sentRect.height > 0) {
        const relTop = sentRect.top - scrollerRect.top + el.scrollTop
        const relBottom = sentRect.bottom - scrollerRect.top + el.scrollTop
        if (relBottom > el.scrollTop + el.clientHeight - 10) {
          targetTop = Math.min(maxScroll, Math.max(0, relBottom - el.clientHeight + 14))
        } else if (relTop < el.scrollTop) {
          targetTop = Math.max(0, relTop - 8)
        } else {
          updateSheetScrollMetrics()
          return
        }
      }
    }
  }
  markProgrammaticScroll(450)
  const reduceMotion = typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
  if (!reduceMotion && typeof el.scrollTo === 'function') {
    try {
      el.scrollTo({ top: targetTop, behavior: 'smooth' })
    } catch {
      el.scrollTop = targetTop
    }
  } else {
    el.scrollTop = targetTop
  }
  requestAnimationFrame(updateSheetScrollMetrics)
}
// The step list grows while the reply is prepared, and the sheet follows it as
// it follows the sentences, unless somebody has taken the scroll.
watch(
  () => props.statusSteps.map((r) => r.segments.length).join(','),
  () => {
    if (props.flow) requestAnimationFrame(() => followActiveSentenceInSheet())
  },
  { flush: 'post' },
)
// Whether the open line has the focus. Read here and not handed in, because it
// is the slot inside this wrapper that has it — the host would have to report
// a thing this element already sees.
const lineFocused = ref(false)
function syncLineFocused() {
  if (typeof document === 'undefined') return
  const active = document.activeElement
  lineFocused.value = !!active && !!writeLineEl.value && writeLineEl.value.contains(active)
}


// ---- active turn: Resona's latest line + the user's answer beneath it ----
// The whole on-screen voice is exactly this one exchange. Everything earlier is
// gone from view (it lives in the parent's messages[], never here).
const said = computed<VoiceUtterance | null>(() => {
  for (let i = props.trail.length - 1; i >= 0; i--) {
    if (props.trail[i]!.role === 'assistant') return props.trail[i]!
  }
  return null
})
// Before Resona's very first reply there is no `said` to stand beneath — without
// this, the opening exchange rendered nothing at all until the reply landed, so
// the user's own line and Resona's reply appeared to arrive together. Once the
// user has spoken, stand the box up early (listening, no said text yet) so the
// wait itself is visible instead of silent.
const isFirstTurnPending = computed(() => !said.value && props.trail.some(u => u.role === 'user'))
// The human's line of THIS exchange. Two dialog texts stand at a time and they
// are the two of one exchange: the agent's words, and the human's line beside
// them. Which human line that is depends on where the exchange has got to — the
// one written SINCE the reply if there is one, otherwise the one that brought
// the reply about. That second case is the ordinary one, and leaving it out left
// the reply standing alone with the question that produced it nowhere on screen.
const answer = computed<VoiceUtterance | null>(() => {
  const s = said.value
  if (s) {
    const i = props.trail.findIndex(u => u.id === s.id)
    const nxt = i >= 0 ? props.trail[i + 1] : undefined
    if (nxt && nxt.role === 'user') return nxt
    for (let k = i - 1; k >= 0; k--) {
      if (props.trail[k]!.role === 'user') return props.trail[k]!
    }
    return null
  }
  if (!isFirstTurnPending.value) return null
  for (let i = props.trail.length - 1; i >= 0; i--) {
    if (props.trail[i]!.role === 'user') return props.trail[i]!
  }
  return null
})

// Where that line stands: ABOVE the agent's words when it came first — the
// question, then the answer, in the order they were spoken.
const answerAbove = computed(() => {
  const s = said.value
  const a = answer.value
  if (!s || !a) return false
  const i = props.trail.findIndex(u => u.id === s.id)
  const j = props.trail.findIndex(u => u.id === a.id)
  return i >= 0 && j >= 0 && j < i
})

const showSheetHeadActions = computed(() => {
  const s = said.value
  if (!s) return false
  const settledDone = s.id !== props.streamingId && !flowRevealing.value
  const liftReady = !!s.liftable && settledDone
  const speakReady = !!props.canReplay && (props.sounding || props.preparing || props.blocked || settledDone)
  return liftReady || speakReady
})

watch(() => answer.value?.id, () => {
  userExpanded.value = false
})

watch(() => props.coupling?.speakingKey, (sk, prev) => {
  if (sk != null && sk !== prev) userTookScroll = false
})

// ---- what stands, and what is on its way out ----
// Never more than the two texts of one exchange. `standing` is the plain-text
// record of the pair currently up — kept because the sentence DOM is built
// imperatively and is torn down with the keyed body, so there would be nothing
// left to fade once the next turn arrives. `leaving` is that record put back up
// for the length of the fade, and then dropped.
interface TurnRecord {
  id: string | number
  sentences: string[]
  answer: string | null
  answerAbove: boolean
  /** The sentences are a draft that was taken back, standing struck through. */
  struck?: boolean
  /** The height the stack was held at, in CSS pixels, where it was capped. */
  cap?: number
}
let standing: TurnRecord | null = null
const leaving = ref<TurnRecord | null>(null)
const LEAVE_MS = 620
let leaveTimer: ReturnType<typeof setTimeout> | null = null

watch(
  () => (said.value ? said.value.id : null),
  (nextId, prevId) => {
    if (prevId == null || prevId === nextId) return
    const gone = standing
    standing = null
    if (!gone || gone.id !== prevId) return
    if (!gone.sentences.length && !gone.answer) return
    if (leaveTimer) clearTimeout(leaveTimer)
    // The watcher runs before the keyed body is rebuilt, so the cap last
    // written is still the cap of the stack that is leaving.
    leaving.value = Number.isFinite(capWritten) && capWritten >= 0 && capEl
      ? { ...gone, cap: Math.round(capWritten) }
      : gone
    leaveTimer = setTimeout(() => {
      leaving.value = null
      leaveTimer = null
    }, LEAVE_MS)
  },
)

// ---- the standing words: sentence by sentence, built by hand ----
// The voice owns no API, so nothing here is SSE-bound; what arrives is the
// trail entry's text, and the turn's rhythm is made in this component.
// Sentence splitting, the sentence DOM and the entrance belong to the shared
// engine — the same words, treated the same way, wherever the platform speaks.

/** The line still being spoken, read live so a growing text is picked up. */
const streamingLiveText = computed(
  () => props.trail.find(u => u.id === props.streamingId)?.text ?? ''
)

/** The reply's language. No i18n here on purpose: the document's own lang is
 *  the same truth on this app, and the voice must not depend on its host. */
function voiceLocale(): string {
  return document.documentElement.lang || navigator.language || 'en'
}

// Which turn stands in the container, how many of its sentences are in it, and
// the text those sentences were made from — the last is what tells a pass that
// brought new words from one that only re-ran. Off the reactive path, with
// everything else imperative here.
//
// `split` is the turn's own cutter and `splitBy` says whose it is. Both are
// fixed at the turn's first pass and then held: re-cutting mid-turn would make
// sentences that already stand jump, and the cutter has to outlive the coupling
// it came from — the parent takes that away the instant the voice is switched
// off in the main menu, with the turn's words still on screen.
interface RenderedFor {
  id: string | number | null
  /** Which paragraph of this turn is the one on the surface, -1 before the first. */
  para: number
  /** The last piece of it that has been reached, -1 before the first. */
  upTo: number
  /** In flow mode without acoustic voice, the index of the single sentence allowed to enter next. */
  flowSeqUpTo: number
  /** The pieces that are ON the surface, in their order, as they were placed. */
  shown: string[]
  /** How many withdrawn drafts of this turn have already been shown. */
  struck: number
  text: string
  split: (text: string) => string[]
  splitBy: 'voice' | 'speech'
  /** One drift warning per turn, not one per pass. */
  warned: boolean
}
function freshRender(id: string | number | null, c: VoiceCoupling | null): RenderedFor {
  return {
    id,
    para: -1,
    upTo: -1,
    flowSeqUpTo: -1,
    shown: [],
    struck: 0,
    text: '',
    split: c ? c.segment : (text: string) => splitVoiceSentences(text, voiceLocale()),
    splitBy: c ? 'speech' : 'voice',
    warned: false,
  }
}
let renderedFor: RenderedFor = freshRender(null, null)
const liveTurnIds = new Set<string | number>()
const flowRevealing = ref(false)
let flowSeqTimer: ReturnType<typeof setTimeout> | null = null
function stopFlowSeq() {
  if (flowSeqTimer) clearTimeout(flowSeqTimer)
  flowSeqTimer = null
  flowRevealing.value = false
}
// From inside there is no end-of-stream signal: quiet for long enough is what
// says the utterance is whole. `quietFor` is the turn the running wait belongs
// to, so a pass that brought nothing new can leave it alone.
const QUIET_MS = 900
let quietTimer: ReturnType<typeof setTimeout> | null = null
let quietFor: string | number | null = null
function stopQuiet() {
  if (quietTimer) clearTimeout(quietTimer)
  quietTimer = null
  quietFor = null
}
function startQuiet(id: string | number, done: () => void) {
  stopQuiet()
  quietFor = id
  quietTimer = setTimeout(() => {
    quietTimer = null
    quietFor = null
    done()
  }, QUIET_MS)
}

// WHERE NO VOICE SPEAKS, READING IS THE CLOCK. A paragraph stands for as long
// as it takes to read and is then replaced by the next one — the surface never
// releases a whole reply, not when the browser refuses to play, not with the voice
// switched off, not when the pieces of the audio and the pieces of the text disagree.
// Releasing everything is what an accumulating surface does, and this one does
// not accumulate. With `stepParagraphs` there is no reading clock either: one
// paragraph stands, and the next one comes up when the human steps to it.
let readTimer: ReturnType<typeof setTimeout> | null = null
let readDue = false
function stopRead() {
  if (readTimer) clearTimeout(readTimer)
  readTimer = null
  readDue = false
}
function readMs(text: string): number {
  return Math.max(2600, Math.min(16000, text.length * 55))
}

// ---- stepping through the paragraphs (stepParagraphs only) ----
// How many paragraphs of the turn are settled, which one stands, and whether a
// voice is leading — the stepper stands only where none is. `browsedPara` is
// the paragraph the human stepped to, null until they do; `lastVoicePara` the
// paragraph the voice last spoke in, so the surface stays where the voice left
// it once the voice has ended. Both belong to the turn and go with it.
const paraCount = ref(0)
const activePara = ref(0)
const voiceLeading = ref(false)
let browsedPara: number | null = null
let lastVoicePara = -1
function resetStepping() {
  browsedPara = null
  lastVoicePara = -1
}
function stepPara(delta: number) {
  const next = Math.max(0, Math.min(paraCount.value - 1, activePara.value + delta))
  browsedPara = next
  renderSentences()
  place()
}

function appendSentence(
  stack: HTMLElement,
  text: string,
  index: number,
  delayMs: number,
  spanMs?: number,
) {
  const el = buildVoiceSentence(text, { charMode: voiceCharMode(voiceLocale()), spanMs })
  stack.appendChild(el)
  revealVoiceSentence(el, delayMs)
}

// Counts every change to the sentences in the stack. The fit is measured again
// when this moves, and not when the layout it produced moves.
let stackRev = 0

/**
 * How many sentences may stand together at the very most. THE SURFACE
 * guarantees the paragraph, not the writer: where a reply arrives without a
 * single blank line in it — and one that is still arriving has none yet at the
 * place it has reached — the whole turn would be one paragraph and would stand
 * whole, which is the accumulation this rule exists to end.
 */
const PARAGRAPH_MAX = 3

/**
 * Which paragraph each sentence of a turn belongs to.
 *
 * The text is cut into sentences ONCE, by the cutter the audio was cut with —
 * cutting paragraph by paragraph instead would make different pieces, and then
 * sentence i and clip i are no longer the same thing. So the sentences are
 * walked back over the text they came from, and every blank line passed on the
 * way starts a paragraph; `max` (PARAGRAPH_MAX) starts one where the writer
 * set none.
 * A sentence that cannot be found again (a cutter that rewrites rather than
 * slices) stays in the paragraph before it, which keeps it standing rather than
 * dropping it — and is counted towards the cap like any other.
 */
function paragraphOf(text: string, parts: string[], max: number): number[] {
  const out: number[] = []
  let at = 0
  let para = 0
  let inPara = 0
  for (const part of parts) {
    const t = part.trim()
    const found = t ? text.indexOf(t, at) : -1
    const breaks = found < 0 ? null : text.slice(at, found).match(/\n[ \t]*\n/g)
    if (breaks || inPara >= max) {
      para += 1
      inPara = 0
    }
    out.push(para)
    inPara += 1
    if (found >= 0) at = found + t.length
  }
  return out
}

function renderSentences() {
  const stack = sentStackEl.value
  const s = said.value
  const streaming = !!s && s.id === props.streamingId

  // Nothing said yet: no words stand.
  if (props.streamingId != null) {
    liveTurnIds.add(props.streamingId)
  }
  if (!s) {
    stopRead()
    stopFlowSeq()
    stack?.replaceChildren()
    stackRev++
    renderedFor = freshRender(null, null)
    standing = null
    stopQuiet()
    resetStepping()
    paraCount.value = 0
    activePara.value = 0
    voiceLeading.value = false
    return
  }
  if (!stack) return

  const setStanding = (sentences: string[], struck = false) => {
    standing = {
      id: s.id,
      sentences,
      answer: answer.value ? answer.value.text : null,
      answerAbove: answerAbove.value,
      struck,
    }
  }

  const fullText = streaming ? streamingLiveText.value : s.text
  const c = props.coupling
  const step = props.stepParagraphs
  if (renderedFor.id !== s.id) {
    stopQuiet()
    stopRead()
    stopFlowSeq()
    stack.replaceChildren()
    stackRev++
    renderedFor = freshRender(s.id, c)
    resetStepping()
    userTookScroll = false
    userExpanded.value = false
    if (sheetScrollerEl.value) {
      markProgrammaticScroll(180)
      sheetScrollerEl.value.scrollTop = 0
      requestAnimationFrame(updateSheetScrollMetrics)
    }
  } else if (
    c &&
    renderedFor.splitBy !== 'speech' &&
    (c.askedKey === s.id || c.pendingKey === s.id || c.speakingKey === s.id)
  ) {
    // A turn that stood silent first and is now replayed aloud adopts the
    // speech segmenter so clip i and sentence i match during playback.
    renderedFor.split = c.segment
    renderedFor.splitBy = 'speech'
    renderedFor.warned = false
  }

  // A draft that was taken back stands ALONE, struck through, in the place the
  // paragraph has. The corrected text takes that place with its first
  // paragraph, so the correction is read where it was made.
  const struckNow = s.withdrawn?.length ?? 0
  if (struckNow > renderedFor.struck) {
    const draft = s.withdrawn![struckNow - 1] ?? ''
    stack.replaceChildren()
    const el = buildVoiceSentence(draft, { charMode: false, extraClass: 'withdrawn' })
    stack.appendChild(el)
    revealVoiceSentence(el, 0)
    stackRev++
    renderedFor.struck = struckNow
    stopFlowSeq()
    renderedFor.para = -1
    renderedFor.upTo = -1
    renderedFor.flowSeqUpTo = -1
    renderedFor.shown = []
    renderedFor.text = ''
    resetStepping()
    setStanding([draft], true)
  }

  const grew = fullText !== renderedFor.text
  renderedFor.text = fullText

  // An empty text has no sentences. The speech cutter returns it as one empty
  // piece, which cleared a struck draft and stood up an empty sentence.
  const parts = fullText.trim() ? renderedFor.split(fullText) : []
  const paras = paragraphOf(fullText, parts, PARAGRAPH_MAX)
  // The last piece of a text that is still arriving may still grow, so it is
  // not a piece yet.
  const settled = streaming ? parts.length - 2 : parts.length - 1

  // HOW FAR THE TURN HAS COME. Where a voice speaks it, that is the piece which
  // is SOUNDING — nothing may stand that is not being heard. Where none does,
  // reading is the clock, or, with `stepParagraphs`, the human stepping. There
  // is no third case in which the whole reply is handed over at once.
  const k = s.id
  let piece = c && c.piece && c.piece.key === k ? c.piece : null
  // A count of null is a count not known yet — the utterance is still being
  // handed over — and says nothing about the cut.
  let mismatched = false
  if (piece && !streaming && piece.total !== null && piece.total !== parts.length) {
    // The voice cut this text into a different number of pieces than the words
    // were cut into, so piece i and piece i are no longer the same thing. The
    // words fall back on the reading clock (with `stepParagraphs`, on the
    // standing paragraph) rather than on standing whole.
    if (!renderedFor.warned) {
      renderedFor.warned = true
      console.warn(`[VOICE] ${piece.total} spoken pieces against ${parts.length}`
        + ' written pieces — this turn is read at reading pace')
    }
    piece = null
    mismatched = true
  }
  // A sound the browser will not start without a gesture is not a clock: the
  // words go on at reading pace (with `stepParagraphs`, the paragraph stands)
  // so the turn can be read at all. Should the
  // human then hand the gesture over, the voice takes the lead back and the
  // paragraph it begins in is the one that stands.
  const blocked = !!c && c.blockedKey === k
  // A voice whose cut differs from the words' is no clock for them, asked
  // for or not: held for it, the words would stand at one sentence while it
  // speaks the rest.
  const asked = !!c && !blocked && !mismatched && renderedFor.splitBy === 'speech'
    && (c.askedKey === k || c.pendingKey === k || c.speakingKey === k)

  let reached: number
  let span: number | undefined
  // Stepped to by hand: the paragraph comes up whole and at once, every
  // sentence in one fade, rather than at the pace of a voice that is not there.
  let browsing = false
  const isLiveFlow = props.flow && liveTurnIds.has(s.id)
  if (piece) {
    reached = Math.min(piece.index, parts.length - 1)
    span = piece.durationMs ?? undefined
    renderedFor.flowSeqUpTo = reached
    stopRead()
    stopFlowSeq()
  } else if (asked) {
    // Asked, and no clip sounding yet: the first piece stands, so the turn is
    // visible at all while its opening clip is being made. Nothing follows it
    // until there is a voice to follow.
    reached = Math.max(renderedFor.upTo, 0)
    renderedFor.flowSeqUpTo = reached
    stopRead()
    stopFlowSeq()
    if (props.flow && (streaming || reached < parts.length - 1)) flowRevealing.value = true
  } else if (props.flow) {
    // Standing in Together's lower speech zone: no reading clock and no
    // paragraph stepper. Restored history stands immediately; live turns build
    // strictly one sentence at a time with 0 hidden placeholder gaps ahead.
    voiceLeading.value = false
    stopRead()
    if (!isLiveFlow) {
      stopFlowSeq()
      reached = settled
    } else if (settled < 0) {
      reached = -1
    } else {
      if (renderedFor.flowSeqUpTo < 0) renderedFor.flowSeqUpTo = 0
      reached = Math.min(renderedFor.flowSeqUpTo, settled)
    }
  } else if (step) {
    // NO VOICE LEADS, AND NO READING CLOCK RUNS. The voice is switched off,
    // refused by the browser, cut differently, or has ended: one paragraph
    // stands whole and stays until the human steps to another one or the
    // next turn replaces it. Where the voice has spoken, the surface stays at
    // the paragraph it ended in; otherwise it opens at the first.
    voiceLeading.value = false
    stopRead()
    if (settled < 0) {
      reached = -1
      paraCount.value = 0
      activePara.value = 0
    } else {
      const maxPara = paras[settled] ?? 0
      paraCount.value = maxPara + 1
      const target = browsedPara !== null
        ? Math.min(browsedPara, maxPara)
        : lastVoicePara >= 0 ? Math.min(lastVoicePara, maxPara) : 0
      activePara.value = target
      reached = settled
      while (reached > 0 && paras[reached] !== target) reached--
      browsing = browsedPara !== null
    }
  } else {
    reached = Math.max(renderedFor.upTo, 0)
    if (readDue) {
      readDue = false
      reached = renderedFor.upTo + 1
    }
    reached = Math.min(reached, settled)
  }
  if (step && (piece || asked)) {
    // The voice leads: the paragraph is the one it speaks in, the stepper
    // steps aside, and what was stepped to by hand gives way to it.
    voiceLeading.value = true
    browsedPara = null
    if (piece) lastVoicePara = paras[reached] ?? 0
    paraCount.value = settled >= 0 ? (paras[settled] ?? 0) + 1 : 0
    activePara.value = paras[reached] ?? 0
  }
  if (reached < 0 || reached >= parts.length) {
    // Nothing of the text is due to stand, or nothing more. What stands stays
    // while the text still holds it: on the reading clock the first piece of a
    // text still arriving is not settled, and a parent that strips a marker
    // takes a second piece away again for a moment. Where the text no longer
    // holds it, it was taken back below what stands (a tool round's preamble,
    // `discard`), and nothing stands, on the voice's clock and on the reading
    // one alike. Left as it was, the preamble stood through the whole tool
    // run; with the voice off or refused by the browser it still did until
    // 2026-11-14, because only the voice's clock was asked. While the turn
    // is still written, a struck draft that the taken-back text had replaced
    // stands again: the corrected text has not begun. A text that is finished
    // and shorter than what was read of it is no take-back of that kind. The
    // reading clock of the taken-back text stops with it.
    const from = renderedFor.upTo - renderedFor.shown.length + 1
    const held = renderedFor.shown.every((t, i) => (parts[from + i] ?? '').startsWith(t))
    if (renderedFor.upTo >= 0 && !held) {
      stopRead()
      stopFlowSeq()
      stack.replaceChildren()
      stackRev++
      renderedFor.shown = []
      renderedFor.para = -1
      renderedFor.upTo = -1
      renderedFor.flowSeqUpTo = -1
      resetStepping()
      const draft = streaming && renderedFor.struck
        ? s.withdrawn?.[renderedFor.struck - 1] : undefined
      if (draft) {
        const el = buildVoiceSentence(draft, { charMode: false, extraClass: 'withdrawn' })
        stack.appendChild(el)
        revealVoiceSentence(el, 0)
        setStanding([draft], true)
      } else {
        setStanding([])
      }
    } else if (renderedFor.upTo < 0 && !renderedFor.struck) {
      // Nothing of the turn stands: the record says so, and carries the
      // human's answer for the fade when the next turn comes.
      setStanding([])
    }
    return
  }

  // ONE PARAGRAPH STANDS, and only one. A paragraph is where the writer put a
  // blank line, and at the latest after PARAGRAPH_MAX pieces — one piece is one
  // sentence, and a single sentence at a time is too radical a cut. When the
  // next paragraph is reached, what stood is REMOVED: one listens and reads
  // along and is present, instead of treating the machine as a text archive
  // that makes one's own memory and thinking unnecessary. Only one paragraph
  // at a time stands: the AI is a counterpart here, and also a withdrawal.
  const para = props.flow ? 0 : (paras[reached] ?? 0)
  let from = props.flow ? 0 : reached
  if (!props.flow) {
    while (from > 0 && paras[from - 1] === para) from--
  }
  const blankParas = props.flow ? paragraphOf(fullText, parts, Number.MAX_SAFE_INTEGER) : null

  // What SHOULD stand is worked out first and then compared with what does.
  // Where the surface already carries the beginning of it, only the tail is
  // added, so that what is lit stays lit; in every other case — the next
  // paragraph, a piece that came out differently once the rest of the sentence
  // had arrived — the surface is cleared and set anew.
  const want = parts.slice(from, reached + 1)
  const kept =
    para === renderedFor.para &&
    want.length >= renderedFor.shown.length &&
    renderedFor.shown.every((t, i) => t === want[i])
  if (!kept) {
    stack.replaceChildren()
    renderedFor.shown = []
    stackRev++
  }
  renderedFor.para = para
  for (let i = renderedFor.shown.length; i < want.length; i++) {
    const part = want[i]
    if (part === undefined) continue
    const idx = from + i
    if (props.flow) {
      const pIdx = blankParas ? (blankParas[idx] ?? 0) : 0
      let pEl = stack.lastElementChild as HTMLElement | null
      if (!pEl || pEl.tagName !== 'P' || pEl.dataset.para !== String(pIdx)) {
        pEl = document.createElement('p')
        pEl.className = 'flow-para'
        pEl.dataset.para = String(pIdx)
        stack.appendChild(pEl)
      } else if (pEl.childNodes.length > 0) {
        pEl.appendChild(document.createTextNode(' '))
      }
      const isActiveNewSentence = idx === reached && (isLiveFlow || !!piece || asked)
      if (!isActiveNewSentence) {
        const el = buildVoiceSentence(part, {
          tag: 'span',
          charMode: false,
          instant: true,
          extraClass: 'flow-sent',
        })
        pEl.appendChild(el)
      } else {
        const locale = voiceLocale()
        const seqSpan = span !== undefined ? span : flowSentenceSpanMs(part, locale)
        const el = buildVoiceSentence(part, {
          tag: 'span',
          charMode: voiceCharMode(locale),
          spanMs: seqSpan,
          extraClass: 'flow-sent',
        })
        pEl.appendChild(el)
        revealVoiceSentence(el, 0)
        if (!piece && !asked && isLiveFlow) {
          if (flowSeqTimer) clearTimeout(flowSeqTimer)
          flowRevealing.value = true
          flowSeqTimer = setTimeout(() => {
            flowSeqTimer = null
            settleVoiceSentence(el)
            if (!streaming && idx >= parts.length - 1) {
              liveTurnIds.delete(s.id)
              flowRevealing.value = false
              if (stack) {
                stack.querySelectorAll<HTMLElement>('.voice-sent').forEach(settleVoiceSentence)
              }
              emit('revealDone', s.id)
              return
            }
            renderedFor.flowSeqUpTo = Math.max(renderedFor.flowSeqUpTo, idx + 1)
            renderSentences()
          }, seqSpan + 45)
        }
      }
      renderedFor.shown.push(part)
      stackRev++
      continue
    }
    const el = buildVoiceSentence(part, {
      charMode: voiceCharMode(voiceLocale()),
      spanMs: browsing ? 360 : (idx === reached ? span : undefined),
    })
    stack.appendChild(el)
    revealVoiceSentence(el, 0)
    renderedFor.shown.push(part)
    stackRev++
  }
  if (props.flow && isLiveFlow && !piece && !asked) {
    if (reached < parts.length - 1) flowRevealing.value = true
  }
  if (props.flow && isLiveFlow && !piece && !asked && !flowSeqTimer) {
    if (reached < settled) {
      renderedFor.flowSeqUpTo = reached + 1
      renderSentences()
      return
    }
    if (!streaming && reached >= parts.length - 1) {
      liveTurnIds.delete(s.id)
      flowRevealing.value = false
      stack.querySelectorAll<HTMLElement>('.voice-sent').forEach(settleVoiceSentence)
    } else {
      flowRevealing.value = true
    }
  }
  if (props.flow && !streaming && !piece && !asked && !flowSeqTimer && liveTurnIds.has(s.id) && reached >= parts.length - 1) {
    liveTurnIds.delete(s.id)
    flowRevealing.value = false
    stack.querySelectorAll<HTMLElement>('.voice-sent').forEach(settleVoiceSentence)
  }
  renderedFor.upTo = reached
  flowRevealing.value = props.flow && (streaming || liveTurnIds.has(s.id))
  setStanding(want)
  if (props.flow) {
    if (piece || isLiveFlow || asked) {
      followActiveSentenceInSheet(piece ? reached : undefined)
    } else {
      requestAnimationFrame(updateSheetScrollMetrics)
    }
  }

  if (!props.flow && !step && !piece && !asked && renderedFor.upTo >= 0 && renderedFor.upTo < settled && !readTimer) {
    const held = parts[renderedFor.upTo] ?? ''
    readTimer = setTimeout(() => {
      readTimer = null
      readDue = true
      renderSentences()
    }, readMs(held))
  }

  if (!streaming) { stopQuiet(); return }
  // From inside there is no end-of-stream signal: quiet for long enough is what
  // says the utterance is whole. Only NEW TEXT restarts the wait — a pass that
  // brought nothing new (the parent rebuilt the trail, an anchor moved) leaves
  // the running wait alone, or a busy parent could postpone the end of the turn
  // indefinitely. The parent clears streamingId on it, which brings the last
  // piece into `settled` on the pass that follows.
  if (!grew && quietFor === s.id) return
  startQuiet(s.id, () => emit('revealDone', s.id))
}

// flush 'post': the keyed .turn-body is rebuilt for a new turn — the ref must
// already point at the DOM this pass is going to write into.
// The coupling is watched field by field, and whether there is one at all:
// what moves during a turn is the piece and the keys, while the object holding
// them may well stay the same one from the first sentence to the last.
watch(
  () => [
    said.value?.id, props.streamingId, streamingLiveText.value,
    !!props.coupling, props.coupling?.piece, props.coupling?.askedKey,
    props.coupling?.pendingKey, props.coupling?.speakingKey, props.coupling?.blockedKey,
  ],
  renderSentences,
  { flush: 'post' },
)

// ---- Faden + placement (IMPERATIVE — never touches a reactive ref) ----
// Screen-space getBoundingClientRect is transform-aware, so the words track the
// object under pan/zoom without ever reading the world transform.
function activeAnchor(): VoiceAnchor | null {
  const s = said.value
  if (!s || !s.anchorId) return null
  return (props.anchors ?? []).find(a => a.id === s.anchorId) ?? null
}
const isAnchored = computed(() => !props.flow && !!activeAnchor())

// ---- what the surface gives back for the effort of writing ----
// The human writes at twice the size everything here is read at, and the line
// SETTLES to that size the moment it is sent — before any answer to it exists,
// so the acknowledgement belongs to the writing and not to the reply. Only a
// line just written settles: a history restored from the journal arrives at its
// standing size, without ceremony. That is what the growth test is for — a
// trail that grew by exactly one, ending in the human's own line.
const SETTLE_MS = 560
const settlingId = ref<string | number | null>(null)
let trailLen = -1
let settleTimer: number | undefined
watch(
  () => props.trail.length,
  (n) => {
    const grewByOne = trailLen >= 0 && n === trailLen + 1
    trailLen = n
    if (!grewByOne) return
    const last = props.trail[n - 1]
    if (!last || last.role !== 'user') return
    settlingId.value = last.id
    window.clearTimeout(settleTimer)
    settleTimer = window.setTimeout(() => { settlingId.value = null }, SETTLE_MS)
  },
  { immediate: true },
)
onUnmounted(() => window.clearTimeout(settleTimer))

// Where the open line stands, as a fraction of the surface's height: a little
// below the middle, where a page is read from. Everything the turn carries
// grows UPWARD from it, so the human writes at the same height on the screen
// however long the exchange gets: every new input scrolls so that the user
// always writes at the vertical centre of the screen or slightly below.
const WRITE_LINE_AT = 0.55
/** Air between the surface's top edge and the turn standing under it. */
const TURN_TOP_GAP = 24

// ---- bottom guard: the words never cover the surface's own input line ----
// Resona's replies run to ten sentences; unguarded the stack grows straight
// down across the Werkstatt-Journal strip and the write line, and the chips
// standing after it land off-screen. So the stack is capped at the room
// between the turn's top edge and the speak-line, and what does not fit fades
// out at that edge. Nothing is lost with it: the whole utterance stays
// reachable through lift-out, the acoustic voice, and the journal.
// The surplus always leaves by the FOOT, wherever the turn stands. A reply is
// read from its first sentence — that is where it says what it is answering —
// so the head stays and the newest lines are the ones that fall away.
const STACK_FADE_BOTTOM = 'linear-gradient(180deg, #000 0, #000 calc(100% - 44px), transparent 100%)'
// ---- fitting the turn to its room ----
// A reply longer than the space over the open line used to lose its end. It
// does not have to: a column set for a short answer is holding width it could
// spend, air between sentences it can close, and leading it can narrow. The
// rungs go from the platform's own setting to the tightest that still reads;
// the first one that fits is the one that stands. Cutting is what happens when
// even the last rung is too small, and then it is the FOOT that goes.
const FIT_RUNGS = [
  { wide: 1.00, air: 0.55, lead: 1.60 },
  { wide: 1.16, air: 0.44, lead: 1.54 },
  { wide: 1.32, air: 0.33, lead: 1.47 },
  { wide: 1.48, air: 0.23, lead: 1.40 },
  { wide: 1.64, air: 0.14, lead: 1.35 },
]
// Re-measured when something the fit is MADE FROM changes, and never per frame:
// each rung costs a forced layout. The key holds only inputs — the turn, the
// sentences standing in it, the human's line, the buttons, the size of the
// surface and of the window (the column is set in vw), the zoom, the mode —
// and nothing the rungs themselves change. On 2026-11-24 it held the room left
// over after the human's line, and that line wraps differently on every rung:
// a question that took one line less on the wider column changed the room,
// the room changed the key, and the fit jumped between two rungs at 60 Hz.
let fitKey = ''
/**
 * @param widen  whether the rung may widen the column; at an object it may
 *               not, and only the air and the leading narrow
 */
function applyRung(el: HTMLElement, i: number, widen = true) {
  const r = FIT_RUNGS[Math.max(0, Math.min(FIT_RUNGS.length - 1, i))]!
  el.style.setProperty('--voice-wide', widen ? String(r.wide) : '1')
  el.style.setProperty('--voice-air', `${r.air}em`)
  el.style.setProperty('--voice-lead', String(r.lead))
}
function fitInputs(mode: string, base: DOMRect, extra = ''): string {
  const s = said.value
  const a = answer.value
  return [
    mode, props.stepParagraphs ? 'step' : 'clock',
    paraCount.value > 1 ? `${activePara.value}/${paraCount.value}` : '',
    voiceLeading.value ? 'voice' : '',
    renderedFor.id, stackRev,
    a ? a.text : '', answerAbove.value ? 'above' : 'below',
    s && s.id === props.streamingId ? 'live' : 'done',
    s?.liftable ? props.liftLabel : '',
    props.canReplay ? (props.blocked ? props.tapLabel : props.replayLabel) : '',
    Math.round(base.width), Math.round(base.height), window.innerWidth,
    props.zoom, extra,
  ].join('|')
}
/**
 * Puts up the first rung on which what is measured fits the room.
 * @param key   the inputs the fit is made from (fitInputs)
 * @param room  screen pixels available
 * @param need  screen pixels taken on the rung now applied, measured anew per rung
 * @param widen whether the column may widen (see applyRung)
 */
function fitToRoom(key: string, room: number, need: () => number, widen = true) {
  const t = turnEl.value
  if (!t || !sentStackEl.value) return
  if (key === fitKey) return
  fitKey = key
  for (let i = 0; i < FIT_RUNGS.length; i++) {
    applyRung(t, i, widen)
    if (need() <= room) return
  }
}
// Glyph metrics change when a web font arrives, and nothing in the key does.
function refit() { fitKey = '' }

// What was last written, so a per-frame guard is a comparison and not a style
// write. The element is tracked with it: a new turn is a new .sent-stack (the
// keyed .turn-body rebuilds it) and that one carries no inline style yet.
let capEl: HTMLElement | null = null
let capWritten = -1
// Which edge is faded: none, or the foot.
type CapEdge = '' | 'bottom'
let capEdge: CapEdge = ''
/**
 * @param room  screen pixels the stack may take, or null for as much as it wants
 */
function capStack(room: number | null) {
  const stack = sentStackEl.value
  if (!stack) return
  if (stack !== capEl) { capEl = stack; capWritten = -1; capEdge = '' }
  // The turn is transform-scaled by zoom from its top edge, so a screen
  // distance is that many CSS pixels only at 1:1. The cap is a length INSIDE
  // the scaled box and has to be divided by the scale.
  const z = props.zoom > 0 ? props.zoom : 1
  const cap = room === null ? Infinity : Math.max(0, room / z)
  if (cap !== capWritten && (cap === Infinity || Math.abs(cap - capWritten) >= 1)) {
    if (cap === Infinity) stack.style.removeProperty('max-height')
    else stack.style.maxHeight = `${Math.round(cap)}px`
    capWritten = cap
  }
  // The fade says "there is more"; it only appears when something is really
  // cut off. Always on, it would dim a line of every short reply.
  const edge: CapEdge = stack.scrollHeight > cap + 1 ? 'bottom' : ''
  if (edge !== capEdge) {
    if (edge) {
      stack.style.setProperty('-webkit-mask-image', STACK_FADE_BOTTOM)
      stack.style.setProperty('mask-image', STACK_FADE_BOTTOM)
    } else {
      stack.style.removeProperty('-webkit-mask-image')
      stack.style.removeProperty('mask-image')
    }
    capEdge = edge
  }
}

// What was last written, so the per-frame placement is a comparison and not a
// write. One record per property, whichever branch wrote it: the turn's left
// edge (null while CSS centres it), its top edge, and the thread.
let leftWritten: number | null = null
let topWritten: number | null = null
let dWritten = ''
function writeLeft(t: HTMLElement, left: number | null) {
  if (left === leftWritten) return
  if (left === null) t.style.removeProperty('left')
  else t.style.left = `${left}px`
  leftWritten = left
}
function writeTop(t: HTMLElement, top: number) {
  if (top === topWritten) return
  t.style.top = `${top}px`
  topWritten = top
}
function writeThread(p: SVGPathElement | null, d: string) {
  if (!p || d === dWritten) return
  p.setAttribute('d', d)
  dWritten = d
}
function place() {
  if (props.flow) return
  const root = rootRef.value
  const t = turnEl.value
  const p = fadenPathEl.value
  if (!root || !t) return
  const base = root.getBoundingClientRect()
  const a = activeAnchor()
  const r = a ? a.getRect() : null
  const z = props.zoom > 0 ? props.zoom : 1
  const stack = sentStackEl.value
  if (!a || !r) {
    // No object to stand at: the exchange stands in the middle of the surface,
    // and what is held still there is the OPEN LINE — not the block around it.
    // Whatever the turn carries above the line grows upward, so the human keeps
    // writing at the same height on the screen while the exchange gets longer.
    // Horizontally the box still centres itself in CSS; only the height is
    // measured, because only the height depends on what has been said.
    writeLeft(t, null)
    writeThread(p, '')
    const wl = writeLineEl.value
    // Everything above the open line: the stack at its full height, and the
    // rest (the human's question, the buttons, the air between), which is the
    // distance from the turn's top edge to the open line less the height the
    // stack stands at now — so a cap already written changes nothing in it.
    const measure = () => {
      const tTop = t.getBoundingClientRect().top
      const wr = wl ? wl.getBoundingClientRect() : null
      const stackNow = stack ? stack.getBoundingClientRect().height : 0
      const otherAbove = Math.max(0, (wr ? wr.top : tTop) - tTop - stackNow)
      return {
        otherAbove,
        need: otherAbove + (stack ? stack.scrollHeight * z : 0),
        writeH: wr ? wr.height : 40,
      }
    }
    // Three things are given up before anything is cut, in this order, and
    // each one only once the one before it has run out:
    //   1. what the column itself holds — width, then the air between the
    //      sentences, then the leading (fitToRoom);
    //   2. the room BELOW the open line — the line rests at 0.55 and is pushed
    //      down from there, as far as the last place it can still stand whole
    //      ("in der Bildschirmmitte ODER LEICHT DARUNTER");
    //   3. only then the foot of the paragraph, faded out at its edge.
    // Each rung is checked with EVERYTHING above the line measured on that
    // rung, against the whole room up to where the line rests: the human's
    // question wraps differently on a wider column, and checked on the room
    // it left on another rung, the fit never came to rest.
    const target = base.top + base.height * WRITE_LINE_AT
    fitToRoom(fitInputs('free', base), Math.max(0, target - (base.top + TURN_TOP_GAP)), () => measure().need)
    const { otherAbove, need, writeH } = measure()
    // The lowest the open line may stand and still be whole above the surface's
    // own foot. Measured, because the line grows with what is written into it.
    const floorTop = base.bottom - writeH - 28
    const lineTop = Math.min(Math.max(target, base.top + TURN_TOP_GAP + need), floorTop)
    const room = Math.max(0, lineTop - (base.top + TURN_TOP_GAP))
    const fits = need <= room
    capStack(fits ? null : room - otherAbove)
    writeTop(t, Math.round(fits ? lineTop - need - base.top : TURN_TOP_GAP))
    return
  }
  const tr = t.getBoundingClientRect()
  const bw = tr.width || 320
  const gap = 22
  const onRight = (base.right - r.right) > (bw + gap + 16)
  const left = Math.round(onRight ? (r.right - base.left + gap) : (r.left - base.left - gap - bw))
  // No clamp: the words belong to the thing. If the thing leaves the view,
  // the words leave with it — never held back at the glass edge.
  const top = Math.round(r.top - base.top)
  writeLeft(t, left)
  writeTop(t, top)
  // Same guard when the words stand at an object: the turn's top edge is the
  // anchor's, just written above — the rect for it is already in hand. There
  // the column hangs from the thing, so the foot of the surface is the limit.
  // No widening there: the column is beside the thing it speaks about, and a
  // wider one would cover it. It closes its air and narrows its leading only.
  // The room is set by where the object is, which the rungs do not move.
  const objRoom = base.bottom - 96 - r.top - 24
  fitToRoom(fitInputs('object', base, String(Math.round(objRoom / 10))), objRoom,
    () => (stack ? stack.scrollHeight * z : 0), false)
  capStack(objRoom)
  if (p) {
    // From the box as it has just been placed, not as the last frame left it:
    // otherwise every move of the object wrote the thread twice.
    const x1 = onRight ? left : left + bw
    // 16px down the box = its first line of text; that point sits 16 * zoom
    // below the box top once the turn scales with the board.
    const y1 = top + 16 * props.zoom
    // The thread must TOUCH the box border, not vanish into its middle. Aim at
    // the centre, then walk back out to where the centre->source line crosses
    // the rectangle: scale the direction by the nearer of the two axis limits
    // (s = min(halfW/|dx|, halfH/|dy|)). That crossing is the endpoint.
    const cx = (r.left + r.right) / 2 - base.left
    const cy = (r.top + r.bottom) / 2 - base.top
    const hw = (r.right - r.left) / 2 || 1
    const hh = (r.bottom - r.top) / 2 || 1
    const vx = x1 - cx
    const vy = y1 - cy
    const s = Math.min(hw / (Math.abs(vx) || 1e-6), hh / (Math.abs(vy) || 1e-6))
    const x2 = cx + vx * s
    const y2 = cy + vy * s
    // Bow the thread; the control point stays on the source side (outside the
    // box), so the curve approaches the border from outside and never dips in.
    const mx = (x1 + x2) / 2
    const my = (y1 + y2) / 2 - 20
    writeThread(p, `M ${x1} ${y1} Q ${mx} ${my} ${x2} ${y2}`)
  }
}

// The words are part of the scene: anchored or resting, they track the board
// every frame (pan / zoom / drag / growing text). A few rect reads per frame,
// and a write only where a number has actually changed — negligible, and
// entirely off the reactive path.
let raf = 0
function loop() { place(); raf = requestAnimationFrame(loop) }
function startLoop() { if (!raf) raf = requestAnimationFrame(loop) }
function stopLoop() { if (raf) { cancelAnimationFrame(raf); raf = 0 } }
watch([flowRevealing, () => props.speak, () => props.lineEmpty], () => {
  syncLineFocused()
}, { flush: 'post' })

watch([said, answer], () => {
  place()
  // The human answers while the turn stands, and renderSentences does not run
  // for that — it watches the said line, not the answer. Without this the pair
  // would fade out missing the half the human wrote.
  if (standing && said.value && standing.id === said.value.id) {
    standing.answer = answer.value ? answer.value.text : null
    standing.answerAbove = answerAbove.value
  }
}, { flush: 'post' })

watch([sheetScrollerEl, sentStackEl, () => props.sheetHidden], () => {
  if (!props.flow || typeof ResizeObserver === 'undefined') return
  sheetResizeObserver?.disconnect()
  sheetResizeObserver = new ResizeObserver(() => updateSheetScrollMetrics())
  if (sheetScrollerEl.value) sheetResizeObserver.observe(sheetScrollerEl.value)
  if (sentStackEl.value) sheetResizeObserver.observe(sentStackEl.value)
  requestAnimationFrame(updateSheetScrollMetrics)
}, { flush: 'post', immediate: true })

onMounted(() => {
  if (!props.flow) {
    window.addEventListener('resize', place)
    document.fonts?.addEventListener?.('loadingdone', refit)
    place()
    startLoop()
  } else {
    window.addEventListener('resize', updateSheetScrollMetrics)
    document.fonts?.addEventListener?.('loadingdone', updateSheetScrollMetrics)
  }
  // A turn can already stand at mount (restored history): the watcher only
  // fires on change, so the first render is asked for here.
  renderSentences()
  if (props.flow) requestAnimationFrame(updateSheetScrollMetrics)
})
onUnmounted(() => {
  window.removeEventListener('resize', place)
  window.removeEventListener('resize', updateSheetScrollMetrics)
  document.fonts?.removeEventListener?.('loadingdone', refit)
  document.fonts?.removeEventListener?.('loadingdone', updateSheetScrollMetrics)
  sheetResizeObserver?.disconnect()
  sheetResizeObserver = null
  stopLoop()
  stopQuiet()
  stopFlowSeq()
  if (leaveTimer) { clearTimeout(leaveTimer); leaveTimer = null }
})
</script>

<style scoped>
.resona-voice {
  position: relative; width: 100%; height: 100%;
  flex: 1 1 auto; min-height: 0;
  display: flex; flex-direction: column; justify-content: flex-end;
  background: transparent; color: #ece3d2;
}
.resona-voice.flow {
  height: 100%;
  flex: 1 1 auto;
  min-height: 0;
  justify-content: space-between;
}
.resona-voice.flow.sheet-hidden {
  height: auto;
  flex: 0 0 auto;
}
.resona-voice.flow .turn {
  position: relative;
  left: auto;
  top: auto;
  width: min(100%, 68ch);
  margin: 0 auto;
  flex: 1 1 auto;
  min-height: 0;
  display: flex;
  flex-direction: column;
  transform: none;
  pointer-events: auto;
  --voice-lead: 1.54;
  --figure-tint: #c5d9ed;
}
.resona-voice.flow .turn::before {
  display: none;
}
.resona-voice.flow .flow-exchange-body {
  flex: 1 1 auto;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 0.42rem;
}
.resona-voice.flow .sheet-head {
  flex: 0 0 auto;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.85rem;
  min-height: 24px;
  padding-bottom: 0.48rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}
.resona-voice.flow .sheet-user-words.turn-answer {
  margin: 0;
  flex: 1 1 auto;
  min-width: 0;
  border-left: 2px solid rgba(245, 166, 35, 0.85);
  padding-left: 0.68rem;
  font-size: 0.93rem;
  line-height: 1.44;
  color: #f3c878;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.resona-voice.flow .sheet-user-words.turn-answer.expandable {
  cursor: pointer;
}
.resona-voice.flow .sheet-user-words.turn-answer.expanded {
  display: block;
  -webkit-line-clamp: unset;
  line-clamp: unset;
  overflow: visible;
}
.resona-voice.flow .sheet-user-words.turn-answer.settling {
  animation: turnfade 0.35s ease both;
}
.resona-voice.flow .sheet-head-actions {
  user-select: none;
  -webkit-user-select: none;
  flex: 0 0 auto;
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  gap: 0.48rem;
}
.resona-voice.flow .sheet-body-wrap {
  position: relative;
  flex: 1 1 auto;
  min-height: 0;
  display: flex;
  flex-direction: column;
}
.resona-voice.flow .sheet-scroller {
  flex: 1 1 auto;
  min-height: 0;
  overflow-y: auto;
  overflow-x: hidden;
  overscroll-behavior: contain;
  scrollbar-width: none;
  padding-right: 0.72rem;
  padding-top: 0.12rem;
  padding-bottom: 0.25rem;
}
.resona-voice.flow .sheet-scroller::-webkit-scrollbar {
  display: none;
}
.resona-voice.flow .sheet-scroller.fade-top {
  -webkit-mask-image: linear-gradient(180deg, transparent 0, #000 28px, #000 100%);
  mask-image: linear-gradient(180deg, transparent 0, #000 28px, #000 100%);
}
.resona-voice.flow .sheet-scroller.fade-bottom {
  -webkit-mask-image: linear-gradient(180deg, #000 0, #000 calc(100% - 32px), transparent 100%);
  mask-image: linear-gradient(180deg, #000 0, #000 calc(100% - 32px), transparent 100%);
}
.resona-voice.flow .sheet-scroller.fade-both {
  -webkit-mask-image: linear-gradient(180deg, transparent 0, #000 28px, #000 calc(100% - 32px), transparent 100%);
  mask-image: linear-gradient(180deg, transparent 0, #000 28px, #000 calc(100% - 32px), transparent 100%);
}
.resona-voice.flow .sheet-scroll-rail {
  position: absolute;
  top: 4px;
  bottom: 4px;
  right: 0;
  width: 3px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.08);
  pointer-events: none;
}
.resona-voice.flow .sheet-scroll-thumb {
  position: absolute;
  left: 0;
  width: 3px;
  border-radius: 999px;
  background: rgba(214, 228, 242, 0.44);
}
.resona-voice.flow .turn-said {
  text-align: left;
}
.resona-voice.flow .sent-stack {
  display: block;
  max-height: none;
  overflow: visible;
}
.resona-voice.flow .sent-stack :deep(.flow-para) {
  margin: 0;
  line-height: var(--voice-lead, 1.54);
}
.resona-voice.flow .sent-stack :deep(.flow-para + .flow-para) {
  margin-top: 0.62em;
}
.resona-voice.flow .sent-stack :deep(.voice-sent) {
  display: inline;
  margin: 0;
}
.resona-voice.flow .sent-stack :deep(.flow-sent) {
  font-size: 0.95rem;
  color: #d6e4f2;
  text-shadow: none;
}
.resona-voice.flow .lift-btn {
  display: inline-flex;
  margin: 0;
}
.resona-voice.flow :deep(.speak-btn) {
  margin: 0;
  color: rgba(255, 255, 255, 0.56);
}
.resona-voice.flow :deep(.speak-btn:hover) {
  color: rgba(255, 255, 255, 0.94);
}
.resona-voice.flow .turn-phase-note {
  margin-top: 0.24rem;
}
.resona-voice.flow .turn-phase-note.pre-turn-wait {
  flex: 0 0 auto;
  margin-top: 0.35rem;
}
.resona-voice.flow .turn-error-note {
  flex: 0 0 auto;
  margin-top: 0.35rem;
}
.resona-voice.flow .turn-writing {
  flex: 0 0 auto;
  margin-top: auto;
  padding-top: 0.45rem;
  width: 100%;
}
.resona-voice.flow .turn-writing.has-exchange {
  border-top: 1px solid rgba(255, 255, 255, 0.11);
  padding-top: 0.68rem;
  margin-top: 0.4rem;
}
.resona-voice.flow .write-caret {
  top: 0.14rem;
  width: 2.5px;
  height: 1.42rem;
  border-radius: 1px;
  background: #ffb300;
  animation: write-caret-blink 1.06s step-end infinite;
}

/* ---- Faden ---- */
.faden-layer { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; overflow: visible; z-index: 1; }
.faden { fill: none; stroke: rgba(255, 179, 0, 0.42); stroke-width: 1; stroke-dasharray: 3 4; }

/* ---- The active turn: stands at its object or its board spot ---- */
.turn {
  position: absolute; z-index: 2;
  /* Unanchored, the exchange stands in the MIDDLE of the surface: the two
     sides run under each other in one column, the agent's words pulled to its
     right edge and the human's line to its left. That opposition is only
     legible in a column that has a middle — pushed against the left of the
     screen, a right-aligned line means nothing. The spot the parent passes is
     already the centred top left (see place()); this is the no-spot fallback
     and centres the same way. */
  /* The three the turn gives up, in this order, when a reply is longer than
     the room over the open line: first the column widens, then the air between
     the sentences closes, then the leading narrows. Written by fitToRoom();
     the values here are the platform's own setting, which is what a reply that
     fits keeps. Type size is NOT among them — a workshop reads this from a
     distance, and the smaller it gets the less it is read at all. */
  --voice-wide: 1;
  --voice-air: 0.55em;
  --voice-lead: 1.6;
  --voice-col: min(calc(min(56ch, 40vw) * var(--voice-wide)), 74vw);
  left: calc((100% - var(--voice-col)) / 2);
  /* Only the frame before the first measurement uses this: place() writes the
     height in pixels, from where the OPEN LINE has to stand. */
  top: 40%;
  width: var(--voice-col);
  pointer-events: none;
  transform: scale(v-bind(zoom));
  /* Scaled about its top centre, so the centred column keeps its middle at the
     middle of the surface at every zoom, and its top edge where place() put it. */
  transform-origin: top center;
}

/* ---- The ground the words are read on ----
   The board underneath carries cards, and one that comes to lie behind the turn
   takes the line with it — the human's own line above all, which is white on
   whatever happens to be there. What stands behind the block is a haze and not
   a card: it darkens and blurs the board and is masked away towards its own
   border, so there is a ground to read on and no frame around the words. The
   turn keeps standing ON the surface. */
.turn::before {
  content: '';
  position: absolute;
  inset: -1.5rem -1.9rem -1.2rem;
  z-index: -1;
  border-radius: 1.75rem;
  /* The board's OWN ground, not a panel: over the empty surface the plate is
     the colour that is already there and cannot be seen at all, and over a
     card it pulls the card back towards that ground. A panel tone would be
     lighter than the board and would stand there as a rectangle in mid-air
     whenever nothing lay behind the words. */
  background: rgb(var(--bg-base-rgb) / 0.62);
  -webkit-backdrop-filter: blur(14px) saturate(0.9);
  backdrop-filter: blur(14px) saturate(0.9);
  -webkit-mask-image: radial-gradient(115% 115% at 50% 50%, #000 52%, transparent 100%);
  mask-image: radial-gradient(115% 115% at 50% 50%, #000 52%, transparent 100%);
  pointer-events: none;
}
/* Standing at an object, the turn is placed in pixels by place() and keeps the
   board's scale from its top left — it belongs to the thing, not to the middle. */
.turn.anchored {
  width: min(40ch, 30vw);
  /* The pixel left edge and the thread's endpoint are computed from the top
     left, so the scale has to start there. */
  transform-origin: top left;
}
.turn-body { animation: turnfade 0.55s ease both; }
@keyframes turnfade { from { opacity: 0; } to { opacity: 1; } }

/* The dialogue's two sides, set to opposite edges of the block the turn stands
   in: the agent's words right, the human's line left. Which side a line is on
   is the second thing that says who wrote it — the first is its colour (see
   @/assets/voiceText.css). Aligned inside the block, never against the screen:
   the turn stands at the object it speaks about. */
/* ONE right edge for everything the agent says. The sentences used to step in
   from it, one indent per sentence — a descending staircase, which was a form
   for a left-set block and, mirrored, gave every sentence its own right edge:
   the block read as ragged on both sides, which is not flush right at all. */
.turn-said { text-align: right; }

/* The pair the arriving turn replaced, fading off in place. Absolute, so what
   is going never pushes what is coming. */
.turn-leaving {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  animation: turnleave 0.62s ease forwards;
  pointer-events: none;
}
@keyframes turnleave { from { opacity: 1; } to { opacity: 0; } }

/* Waiting for inference never pulses the standing exchange (pulsing as a wait
   sign is deprecated platform-wide; the canonical .wait-ring in .turn-phase-note
   and LlmConnectionStatus carries the wait). */
/* How Resona's words READ is the shared voice's business
   (@/assets/voiceText.css) — nothing about their typography may be set here,
   or this surface would drift away from the platform's own voice again. What
   stays is the air between the sentences of one turn. The sentence nodes are
   built imperatively and carry no scope attribute, so :deep() is what reaches
   them. */
/* The cap itself is written per frame by capStack(); the clipping it needs is
   a constant and belongs here. */
.sent-stack { word-break: break-word; overflow: hidden; }
.sent-stack :deep(.voice-sent) { margin-bottom: var(--voice-air, 0.55em); }
/* The human's own line: white, and flush left. White because it is the one
   writing on this surface that belongs to no agent — every agent carries the
   pigment of the page it stands on, and the human is told apart from all of
   them by carrying none. */
/* Standing above the words it brought about, the line needs its air below it,
   not over it. */
.turn-answer.above { margin-top: 0; margin-bottom: 0.7rem; }
.turn-answer {
  margin-top: 0.7rem; padding-left: 0;
  text-align: left;
  font-size: 1rem; line-height: 1.55; color: #ffffff;
  word-break: break-word;
  animation: turnfade 0.5s ease both;
}
/* A line just written settles from the size it was written at down to the size
   it is read at. It scales from its own left top, so it keeps the edge it was
   written against and comes to rest exactly where it will stand. This is the
   whole of what the surface gives back for the writing, and it happens before
   any answer exists. */
@keyframes answersettle {
  from { transform: scale(2); opacity: 0; }
  35% { opacity: 1; }
  to { transform: scale(1); opacity: 1; }
}
.turn-answer.settling {
  transform-origin: left top;
  animation: answersettle 0.56s cubic-bezier(0.22, 0.75, 0.3, 1) both;
}
@media (prefers-reduced-motion: reduce) {
  .turn-answer.settling { animation: turnfade 0.5s ease both; }
}

/* The turn is click-through so the board underneath still pans; every control
   inside it has to take the pointer back explicitly. The speaker lives in
   SpeakButton.vue and knew nothing about that, so it rendered and did nothing. */
:deep(.speak-btn) {
  pointer-events: auto;
}

.lift-btn {
  user-select: none;
  -webkit-user-select: none;
  pointer-events: auto;
  display: inline-flex; align-items: center; margin-left: 0.6rem;
  padding: 0.1rem 0.6rem; border: 1px solid rgba(255, 179, 0, 0.28);
  border-radius: 999px; background: transparent; color: rgba(255, 179, 0, 0.82);
  font-family: var(--font-sans, system-ui); font-size: 0.72rem; cursor: pointer;
  transition: background 0.15s ease; vertical-align: middle;
}
.lift-btn:hover { background: rgba(255, 179, 0, 0.09); }

/* The paragraph stepper: quieter than the lift button, in the words' own
   light rather than the accent. */
.para-stepper {
  pointer-events: auto;
  display: inline-flex; align-items: center; gap: 0.25rem;
  margin-left: 0.6rem; vertical-align: middle;
  font-family: var(--font-sans, system-ui); font-size: 0.72rem;
  color: rgba(236, 227, 210, 0.88);
}
.para-step-btn {
  display: inline-flex; align-items: center; justify-content: center;
  width: 1.35rem; height: 1.35rem; padding: 0;
  border: 1px solid rgba(236, 227, 210, 0.4); border-radius: 999px;
  background: transparent; color: inherit;
  font: inherit; font-size: 0.84rem; line-height: 1; cursor: pointer;
  transition: background 0.15s ease;
}
.para-step-btn:hover:not(:disabled) { background: rgba(236, 227, 210, 0.09); }
.para-step-btn:disabled { opacity: 0.34; cursor: default; }
.para-step-count { font-variant-numeric: tabular-nums; padding: 0 0.15rem; }

/* ---- Sprechzeile ---- */
/* The open line. No border, no bar, no field: what is being written looks like
   what has been written, because it is the same line one moment earlier. It is
   the one part of the turn that takes the pointer. */
.turn-phase-note {
  display: inline-flex;
  align-items: center;
  gap: 0.48rem;
  margin-top: 0.45rem;
  text-align: left;
  font-size: var(--flow-fs-body);
  line-height: 1.45;
  color: rgba(203, 213, 225, 0.82);
}
.turn-steps-note {
  margin-top: 0.45rem;
  font-size: var(--flow-fs-body);
  line-height: 1.45;
}
.resona-voice.flow .turn-steps-note {
  margin-top: 0.24rem;
}
.turn-wait-ring {
  display: inline-flex;
  align-items: center;
  flex: 0 0 auto;
  color: #90caf9;
}
.turn-wait-ring::after {
  margin-inline-start: 0;
  vertical-align: 0;
  width: 0.92em;
  height: 0.92em;
}
@media (prefers-reduced-motion: reduce) {
  .turn-wait-ring::after {
    animation: none;
    border-color: #90caf9;
  }
}

.turn-error-note {
  margin-top: 0.5rem;
  text-align: left;
  font-size: var(--flow-fs-body);
  line-height: 1.45;
  color: #ef9a9a;
}

.turn-writing {
  margin-top: 0.55rem;
  text-align: left;
  pointer-events: auto;
  position: relative;
}
.write-line-anchor {
  position: relative;
  width: 100%;
}
.turn-writing.revealing {
  opacity: 0;
  pointer-events: none;
}
/* The caret of an untouched line. It stands where the first character will
   stand — at the left edge, on the first line, in the size that line is
   written at — and in the colour the browser's own caret has there
   (caret-color on .write-line), so the one takes over from the other without
   moving or changing. It never takes a click: the line under it does. */
.write-caret {
  position: absolute;
  left: 0;
  top: 0.3rem;
  width: 2px;
  height: 2rem;
  background: #ffb300;
  pointer-events: none;
  animation: write-caret-blink 1.06s step-end infinite;
}
@keyframes write-caret-blink {
  0%, 50% { opacity: 1; }
  50.01%, 100% { opacity: 0; }
}
@media (prefers-reduced-motion: reduce) {
  .write-caret { animation: none; opacity: 1; }
}
</style>
