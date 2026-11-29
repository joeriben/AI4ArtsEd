<!--
  LiveTextField - a text that is released piece by piece, and what each piece
  was released under.

  Segments stand in the order they are released, every token a `<span>`.
  Pointing at a token, or stepping onto it with the arrow keys once the text
  has the focus, shows its values in ONE readout line under the text:
  temperature, each axis word with its value, tempo. Nothing on the tokens
  themselves - no colour, no mark, no second picture of the values: the
  readout is the only place they are said.

  The text is ONE stop for the Tab key, not one per token: inside it the arrow
  keys (and Home / End) walk the tokens, so that a long text is not hundreds of
  presses to cross.

  While the reader is at the end of the text, a new sentence is scrolled into
  view as it arrives; a reader who has scrolled back to read stays where they
  are.

  The values of a token are those the run held when the token was released
  (`controls` of the token), so the line says what was set THEN, and the axes
  are named by the words of the run (`axes`), which stay locked while it goes.
  Built for views/live_text.vue (docs/ELEMENT_STRUCTURE_REGISTRY.md,
  `LiveTextField`).
-->
<template>
  <div class="ltf">
    <div
      ref="box"
      class="ltf-text"
      role="group"
      tabindex="0"
      :aria-label="ariaLabel"
      :aria-activedescendant="keyed !== null ? `${uid}-${keyed}` : undefined"
      @keydown="onKey"
      @blur="keyed = null"
      @mouseleave="hovered = null"
    >
      <span
        v-for="(token, i) in flat"
        :id="`${uid}-${i}`"
        :key="i"
        class="ltf-token"
        :class="{ keyed: keyed === i }"
        @mouseenter="hovered = i"
      >{{ token.text }}</span>
    </div>
    <!-- The line keeps its height whether or not a token is under the pointer:
         the widest line the run can say stands in it unseen, so its coming and
         going - and its wrapping, with many axes - never moves the text above. -->
    <p class="ltf-readout" aria-live="polite">
      <span class="ltf-room" aria-hidden="true">{{ room }}</span>
      <span class="ltf-said">{{ readout }}</span>
    </p>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, useId, watch } from 'vue'
import { useI18n } from 'vue-i18n'

export interface LiveTokenControls {
  temperature: number
  strengths: Record<string, number>
  /** The share of the sentences each axis acts in, where the run plays one. */
  shares?: Record<string, number>
  tempo: number
}
export interface LiveToken {
  text: string
  controls: LiveTokenControls
  index: number
  /** Where the model's state stood on each read axis in the pass that drew
      this token, on the scale of the axis' pairs (0 their negative, 1 their
      positive side); empty or absent where nothing was read. Not shown here:
      the Dahl machine's passion gauge reads it. */
  reading?: Record<string, number> | null
  /** Seconds since the run's first pass. */
  at?: number | null
}

const props = defineProps<{
  /** One array of tokens per released sentence, oldest first. */
  segments: LiveToken[][]
  /** The axes of the run, in the order their values are said. */
  axes: { id: string; word: string }[]
  ariaLabel?: string
}>()

const { t } = useI18n()
const uid = useId()

/** How close to the end the reader has to be for a new sentence to be followed. */
const FOLLOW_SLACK_PX = 24

const box = ref<HTMLElement | null>(null)
const flat = computed(() => props.segments.flat())
/** The token under the pointer, and the one the arrow keys stand on. */
const hovered = ref<number | null>(null)
const keyed = ref<number | null>(null)

/** 0.5, 1, 1.25: the number as it was set, without a trailing zero. */
function num(v: number): string {
  return String(Number(v.toFixed(2)))
}

function line(c: LiveTokenControls | null): string {
  if (!c) return ''
  const parts = [`${t('compare.systemprompt.temperatureLabel')} ${num(c.temperature)}`]
  for (const axis of props.axes) {
    const v = c.strengths?.[axis.id]
    if (typeof v === 'number') parts.push(`${axis.word} ${num(v)}`)
  }
  parts.push(`${t('liveText.tempoLabel')} ${c.tempo > 0 ? t('liveText.tempoValue', { v: num(c.tempo) }) : t('liveText.tempoUnpaced')}`)
  return parts.join(' · ')
}

const readout = computed(() => {
  const i = hovered.value ?? keyed.value
  return line(i !== null ? flat.value[i]?.controls ?? null : null)
})

/** The widest line this run can say: every number at its widest. */
const room = computed(() => {
  const paced = t('liveText.tempoValue', { v: '00.0' })
  const unpaced = t('liveText.tempoUnpaced')
  return [
    `${t('compare.systemprompt.temperatureLabel')} 0.00`,
    ...props.axes.map(a => `${a.word} 0.00`),
    `${t('liveText.tempoLabel')} ${paced.length >= unpaced.length ? paced : unpaced}`,
  ].join(' · ')
})

function onKey(e: KeyboardEvent) {
  const last = flat.value.length - 1
  if (last < 0) return
  const at = keyed.value
  let next: number | null = null
  if (e.key === 'ArrowRight' || e.key === 'ArrowDown') next = at === null ? 0 : Math.min(at + 1, last)
  else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') next = at === null ? last : Math.max(at - 1, 0)
  else if (e.key === 'Home') next = 0
  else if (e.key === 'End') next = last
  if (next === null) return
  e.preventDefault()
  keyed.value = next
  void nextTick(() => document.getElementById(`${uid}-${next}`)?.scrollIntoView({ block: 'nearest' }))
}

watch(() => flat.value.length, async (n, before) => {
  if (n < before) {
    // A new run: what pointed into the old text points at nothing now.
    hovered.value = null
    keyed.value = null
    return
  }
  const el = box.value
  if (!el) return
  // Read before the new sentence is drawn: was the reader at the end?
  const following = el.scrollHeight - el.scrollTop - el.clientHeight <= FOLLOW_SLACK_PX
  await nextTick()
  if (following) el.scrollTop = el.scrollHeight
})
</script>

<style scoped>
.ltf { display: flex; flex-direction: column; gap: 8px; min-height: 0; }

.ltf-text {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 10px 12px;
  border-radius: 6px;
  background: var(--surface-2);
  border: 1px solid rgba(255, 255, 255, 0.08);
  font-size: var(--flow-fs-body);
  line-height: 1.5;
  color: rgba(255, 255, 255, 0.85);
  white-space: pre-wrap;
  outline: none;
}
.ltf-text:focus-visible { border-color: rgba(255, 255, 255, 0.3); }

/* No colour, no mark: a token looks like text. Only the token the arrow keys
   stand on is ringed, so a hand on the keyboard can see where it is. */
.ltf-token { border-radius: 2px; }
.ltf-text:focus-visible .ltf-token.keyed { outline: 1px solid rgba(255, 255, 255, 0.45); }

/* Both lines in one cell: the unseen widest one holds the height. */
.ltf-readout {
  display: grid;
  margin: 0;
  line-height: 1.45;
  font-size: var(--flow-fs-hint);
  font-variant-numeric: tabular-nums;
  color: rgba(255, 255, 255, 0.45);
}
.ltf-room,
.ltf-said { grid-area: 1 / 1; }
.ltf-room { visibility: hidden; }
</style>
