<!--
  FlowRunButton - the trigger inside a band's op node.

  The triangle that starts a run once stood copied by hand FIVE times:
  `.ef-go` (Encoder Fusion), `.da-go` (Denoising Archaeology), `.ba-go` (Bias
  Archaeology 1), `.ct-go` (Bias Archaeology 2) and one in
  `views/x2x_flow.vue`. Four of them were the same character for character - the
  same path, the same six CSS lines, only the class name told them apart. This
  component is those four (docs/ELEMENT_STRUCTURE_REGISTRY.md).

  The fifth stays out, and it is not a parallel structure: in the flow the
  triangle is not the button, the NODE is - it carries hold-to-stop, opens into
  the run panel, and shows the triangle in only one of its phases. What the two
  do share is the drawing of the triangle itself, and that now stands ONCE, in
  `assets/flow-stage.css` (`.play`), where its size step `--flow-play` already
  came from.

  `ready` is ONE state, not two: ready means clickable. The four callers wrote
  it twice (`:class="{ready: canRun}"` and `:disabled="!canRun"`) and always fed
  both from the same condition.

  `number` (2026-09-27) cuts a figure out of the triangle, for a surface that
  starts two runs in order from the bar (components/ShellRun.vue, `steps`). The
  figure is a hole, so it shows whatever the bar stands on in every tone. It sits
  near the triangle's incentre, where a figure at font size 8 (of the 24-unit
  box) keeps about a unit from the two slanted edges. While that run is out the
  figure stands still in the middle of the turning ring, so the bar still says
  which of the runs is the one being waited for.

  `running` changes the drawing IN PLACE (2026-11-24): the same 24-unit svg
  that holds the triangle holds, while a run is out, the waiting ring, the
  platform's one sign for waiting: a quiet track and an arc that turns on it.
  The element stays the same one, so every size given to `.play` (the bar's
  36 px, `--flow-play`, the labelled step) holds the ring as it held the
  triangle and nothing around it moves.

  `label` is the same trigger where it stands IN the surface rather than in
  the bar: the triangle, and beside it the word for what this press makes. It
  exists because Voices cannot use the bar - three synthesisers, three runs,
  each started for itself - and the quiet bordered button it carried instead
  was not recognisable as a start action. Rather than a fourth trigger shape
  on the platform, the
  canonical one takes a word: same triangle, same run colour, same three
  states, so a press that starts something looks the same wherever it stands.
-->
<template>
  <button
    class="fl-run"
    :class="{ ready, running, labelled: !!label }"
    :disabled="!ready"
    :title="title"
    :aria-busy="running || undefined"
    @click="$emit('click')"
  >
    <svg
      class="play"
      viewBox="0 0 24 24"
      :role="running ? 'status' : undefined"
      :aria-hidden="running ? undefined : true"
    >
      <template v-if="running">
        <circle cx="12" cy="12" r="7.5" fill="none" stroke="currentColor" stroke-opacity="0.2" stroke-width="2" />
        <circle class="fl-arc" cx="12" cy="12" r="7.5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-dasharray="12 36" />
        <text v-if="number !== undefined" class="play-number" x="12" y="12" dy="0.36em" text-anchor="middle" font-size="7.5" fill="currentColor">{{ number }}</text>
      </template>
      <template v-else-if="number !== undefined">
        <mask :id="maskId">
          <rect width="24" height="24" fill="#fff" />
          <text class="play-number" x="11.5" y="12" dy="0.36em" text-anchor="middle" font-size="8" fill="#000">{{ number }}</text>
        </mask>
        <path d="M8 5.5 19 12 8 18.5Z" fill="currentColor" :mask="`url(#${maskId})`" />
      </template>
      <path v-else d="M8 5.5 19 12 8 18.5Z" fill="currentColor" />
    </svg>
    <span v-if="label" class="fl-run-label">{{ label }}</span>
  </button>
</template>

<script setup lang="ts">
import { useId } from 'vue'

withDefaults(
  defineProps<{
    /** Ready to run: bright, clickable, lifts on hover. */
    ready?: boolean
    /** What the hover text says; without it the button carries none. */
    title?: string
    /**
     * A run is under way. While it lasts the triangle gives way, in the same
     * place, to the turning ring; the button says it is busy.
     *
     * It is here because the band that used to say this is gone from two
     * surfaces (Denoising Archaeology, Canvas): its middle node pulsed while a
     * run was out, and without a sign the only trigger on the page would sit
     * dimmed and silent for a minute and a half. `ready` is false during a run,
     * so this rides ON TOP of the disabled dimming and must outrank it.
     */
    running?: boolean
    /**
     * The word for what this press makes, beside the triangle. For a trigger
     * that stands IN a surface, where nothing around it says what it starts -
     * in the bar the triangle is alone and needs no word, because there is
     * only one thing to start there.
     */
    label?: string
    /** The figure cut into the triangle, and standing in the ring while the run is out: which of several runs this one is. */
    number?: number
  }>(),
  { ready: false, title: undefined, running: false, label: undefined, number: undefined },
)

// One id per button: two numbered triangles in the same document must not
// point at each other's mask.
const maskId = `fl-run-n-${useId()}`

defineEmits<{ (e: 'click'): void }>()
</script>

<style scoped>
.fl-run { background: none; border: 0; padding: 0; display: flex; cursor: pointer; }
.play-number { font-family: inherit; font-weight: 700; }
.fl-run:disabled { cursor: default; }
.fl-run.ready:hover .play { opacity: 1; }
.fl-run:disabled .play { opacity: 0.18; }
/* AFTER the disabled rule on purpose: same specificity, so source order decides.
   While a run is out the svg holds the ring, at full strength. Until 2026-11-24
   the triangle stood here dimmed, with a 9 px ring in the trigger's corner. */
.fl-run.running .play { opacity: 1; }
/* The arc turns about the centre of the 24-unit box (an svg element's
   transform-origin is taken in its viewBox units). `wait-spin` is the
   platform's one rotation, in assets/flow-stage.css. */
.fl-arc { transform-origin: 12px 12px; animation: wait-spin 1s linear infinite; }
@media (prefers-reduced-motion: reduce) {
  .fl-arc { animation-duration: 3s; }
}

/* With a word beside it the trigger needs a body, because it no longer stands
   alone in an empty bar but under a stack of settings. A thin line on an
   almost-transparent ground was what it had first, and at that weight it
   merged with the background - so it is filled and
   drawn round: a ground the eye reads as a surface, and a line at nearly full
   strength around it. The triangle drops to the label's own size: at
   `--flow-play` it is up to 3.25 rem and would be the loudest mark in the
   column.

   `--fl-run-tone-rgb` / `--fl-run-tone-lit` let a surface give the trigger the
   colour of what it starts - Voices gives each machine's column its own, so
   the column, its name and its trigger are one thing to the eye. Unset, the
   RUN colour stands, which nothing else on these surfaces wears: the chips are
   green where chosen and amber where they carry the other side of a
   distinction, so a press that starts something is never read as one more
   thing to tick. */
.fl-run.labelled {
  --flow-play: 1.05rem;
  --fl-run-tone-rgb: 127 178 255;
  --fl-run-tone-lit: #7fb2ff;
  width: 100%;
  align-items: center;
  justify-content: center;
  gap: 0.45rem;
  padding: 0.5rem 0.75rem;
  border: 1px solid rgb(var(--fl-run-tone-rgb) / 0.8);
  border-radius: 6px;
  background: rgb(var(--fl-run-tone-rgb) / 0.18);
}

.fl-run.labelled .fl-run-label {
  font-family: inherit;
  font-size: var(--flow-fs-sub);
  font-weight: 400;
  color: var(--fl-run-tone-lit);
}

.fl-run.labelled .play { opacity: 1; color: var(--fl-run-tone-lit); }
.fl-run.labelled.ready:hover { background: rgb(var(--fl-run-tone-rgb) / 0.32); }

/* Nothing to run: the body goes and the outline stays, so the trigger keeps
   its place in the column without claiming to be pressable. */
.fl-run.labelled:disabled { background: none; border-color: rgba(255, 255, 255, 0.12); }
.fl-run.labelled:disabled .play { opacity: 0.25; }
.fl-run.labelled:disabled .fl-run-label { color: rgba(255, 255, 255, 0.3); }

/* A run IS out, and `ready` is false while it lasts - so this stands after the
   disabled rules and takes the body back. A machine at work should be the
   liveliest thing in its column, not the faintest. */
.fl-run.labelled.running {
  border-color: rgb(var(--fl-run-tone-rgb) / 0.8);
  background: rgb(var(--fl-run-tone-rgb) / 0.18);
}

.fl-run.labelled.running .fl-run-label { color: var(--fl-run-tone-lit); }
.fl-run.labelled.running .play { opacity: 1; }
</style>
