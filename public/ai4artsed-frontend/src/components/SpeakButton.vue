<!--
  The one speaker control on the platform.

  Persona and Resona show the same four states in the same shape, because it is
  the same act: a voice is waiting, sounding, held back, or offered. Two copies
  of this drifted apart once already — Persona's speaker got a visible wait and
  Resona's circle did not, so the same silence meant two different things
  depending on where you stood.
-->
<template>
  <button
    class="speak-btn"
    :class="{ sounding, waiting, blocked }"
    :title="label"
    :aria-label="label"
    :aria-busy="waiting || undefined"
    @click.stop="emit('press')"
  >
    <svg
      viewBox="0 0 24 24"
      :fill="waiting ? 'none' : 'currentColor'"
      :role="waiting ? 'status' : undefined"
      :aria-hidden="waiting ? undefined : 'true'"
    >
      <template v-if="waiting">
        <circle cx="12" cy="12" r="7.5" fill="none" stroke="currentColor" stroke-opacity="0.22" stroke-width="2.4" />
        <circle class="speak-wait-arc" cx="12" cy="12" r="7.5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-dasharray="12 36" />
      </template>
      <path v-else d="M3 9v6h4l5 5V4L7 9H3zm13.5 3a4.5 4.5 0 0 0-2.5-4.03v8.05A4.5 4.5 0 0 0 16.5 12z" />
    </svg>
  </button>
</template>

<script setup lang="ts">
withDefaults(defineProps<{
  /** Audible right now. */
  sounding?: boolean
  /** Being synthesized. Fifteen to sixty seconds, and the first one loads the model. */
  waiting?: boolean
  /** Finished, but the browser wants a tap before it sounds. */
  blocked?: boolean
  label?: string
}>(), {
  sounding: false,
  waiting: false,
  blocked: false,
  label: '',
})

const emit = defineEmits<{ press: [] }>()
</script>

<style scoped>
.speak-btn {
  display: inline-flex;
  align-items: center;
  margin-left: 0.4rem;
  padding: 0;
  border: none;
  background: none;
  color: rgba(255, 255, 255, 0.22);
  cursor: pointer;
  vertical-align: -0.15em;
  transition: color 0.2s ease;
}

.speak-btn svg {
  width: 16px;
  height: 16px;
}

.speak-btn:hover { color: rgba(255, 255, 255, 0.9); }

.speak-btn.sounding { color: #ffb300; }

/* While speech is being synthesized (15 to 60 s), the speaker swaps in place
   to the platform's canonical turning ring (`wait-spin`, assets/flow-stage.css);
   pulsing as a wait indicator is deprecated platform-wide. */
.speak-btn.waiting {
  color: #ffb300;
}

.speak-wait-arc {
  transform-origin: 12px 12px;
  animation: wait-spin 1s linear infinite;
}

/* Ready and held back: a steady offer until tapped. */
.speak-btn.blocked {
  color: #ffb300;
  opacity: 1;
  transform: scale(1.12);
}

@media (prefers-reduced-motion: reduce) {
  .speak-wait-arc { animation: none; }
}
</style>
