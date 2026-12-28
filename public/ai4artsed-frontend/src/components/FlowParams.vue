<!--
  FlowParams — what the model in the create box may be set to.

  The list under the model chip of the Flow (project lead, 2026-12-23: a click on
  the name opens „eine Liste mit Parametern die gewählt werdne können / < 1:1 > /
  < 1k >“): one line per value, an arrow to either side of it. The arrow at the
  end of a line is pale. Which lines there are, and their steps, is
  lib/runChoices.ts; the box is the one of the model choice (flow-float.css), and
  the page says where it hangs.

  A line keeps the width of its longest value, so the arrows stay under the
  finger that pages through.

  A press or the focus anywhere but here and on the chip (`opener`) closes the
  list, so it is never open under a run or beside a text being written. Escape
  closes it and hands the focus back to the chip.
-->
<template>
  <div ref="root" class="bubbles-float">
    <div v-for="row in rows" :key="row.name" class="param" role="group" :aria-label="t(NAMES[row.name])" dir="ltr">
      <button
        v-for="way in [-1, 1]"
        :key="way"
        type="button"
        class="turn"
        :class="{ after: way === 1 }"
        :aria-disabled="next(row, way) === undefined || undefined"
        :aria-label="t(way === 1 ? 'x2xFlow.paramNext' : 'x2xFlow.paramPrevious', { name: t(NAMES[row.name]) })"
        @click="turn(row, way)"
      >
        <svg width="7" height="11" viewBox="0 0 7 11" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path :d="way === 1 ? 'M1 1l4.5 4.5L1 10' : 'M6 1L1.5 5.5 6 10'" />
        </svg>
      </button>
      <span class="values" aria-live="polite">
        <span v-for="step in row.steps" :key="String(step)" :class="{ on: step === row.value }" dir="auto">{{ nameOf(row, step) }}</span>
      </span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import type { ChoiceName, ChoiceRow, ChoiceValue } from '@/lib/runChoices'

const props = defineProps<{ rows: ChoiceRow[]; opener: HTMLElement | null }>()
const emit = defineEmits<{ choose: [name: ChoiceName, value: ChoiceValue]; close: [] }>()
const { t } = useI18n()

const NAMES: Record<ChoiceName, string> = {
  ratio: 'x2xFlow.paramRatio',
  size: 'x2xFlow.paramSize',
  seconds: 'x2xFlow.paramSeconds',
}

/** A step as the line shows it. */
function nameOf(row: ChoiceRow, step: ChoiceValue): string {
  if (step === null) return t(row.name === 'ratio' ? 'x2xFlow.paramLikeImage' : 'x2xFlow.paramByPrompt')
  if (row.name !== 'seconds') return String(step)
  return t(row.longest ? 'x2xFlow.paramUpToSeconds' : 'x2xFlow.paramInSeconds', { n: step })
}
/** The step beside the one in force, or undefined at the end of the line. */
function next(row: ChoiceRow, way: number): ChoiceValue | undefined {
  return row.steps[row.steps.indexOf(row.value) + way]
}
function turn(row: ChoiceRow, way: number) {
  const step = next(row, way)
  if (step !== undefined) emit('choose', row.name, step)
}

// It stands behind the whole band in the document, as the model choice does
// (FlowBubbles.vue): without the focus, Tab out of the chip reaches Start.
const root = ref<HTMLElement | null>(null)
onMounted(async () => {
  await nextTick()
  root.value?.querySelector<HTMLElement>('.turn:not([aria-disabled])')?.focus({ preventScroll: true })
})

function onElsewhere(event: Event) {
  const at = event.target as Node
  if (!root.value?.contains(at) && !props.opener?.contains(at)) emit('close')
}
function onKey(event: KeyboardEvent) {
  if (event.key !== 'Escape') return
  event.stopPropagation()
  props.opener?.focus({ preventScroll: true })
  emit('close')
}
// At the window and before the page: the prompt field keeps its presses to
// itself, and Safari gives a pressed button no focus to hear Escape with.
onMounted(() => {
  window.addEventListener('pointerdown', onElsewhere, true)
  window.addEventListener('focusin', onElsewhere)
  window.addEventListener('keydown', onKey, true)
})
onBeforeUnmount(() => {
  // A list that lost its values does not come back by itself with the next ones.
  emit('close')
  window.removeEventListener('pointerdown', onElsewhere, true)
  window.removeEventListener('focusin', onElsewhere)
  window.removeEventListener('keydown', onKey, true)
})
</script>

<style scoped src="./flow-float.css"></style>
<style scoped>
.param { display: grid; grid-template-columns: 28px 1fr 28px; gap: 4px; align-items: center; color: #cfe0ff; font-size: var(--flow-fs-hint); }
.turn { display: flex; align-items: center; justify-content: center; width: 28px; height: 28px; padding: 0; border: none; border-radius: 8px; background: none; color: inherit; cursor: pointer; grid-area: 1 / 1; }
.turn.after { grid-column: 3; }
.turn:hover { background: var(--surface-2); }
.turn[aria-disabled] { opacity: 0.28; background: none; cursor: default; }
.turn:focus-visible { outline: 1px solid #7fb2ff; outline-offset: -1px; }
.values { display: grid; grid-area: 1 / 2; min-width: 62px; text-align: center; font-variant-numeric: tabular-nums; white-space: nowrap; }
.values > span { grid-area: 1 / 1; visibility: hidden; }
.values > .on { visibility: visible; }
</style>
