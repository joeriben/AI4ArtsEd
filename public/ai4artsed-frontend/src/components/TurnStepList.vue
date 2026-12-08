<!--
  TurnStepList — the steps of a chat turn at the reply spot while the reply is
  prepared. One row per step: its
  number, what it searched, opened or started, and how long it took. The
  running step carries the canonical `.wait-ring` and counts its seconds.

  The rows come from `usePromptPhaseText().promptSteps`, which builds them from
  the step trail the chat stream carries (`services/turn_steps.py`). The footer
  (`LlmConnectionStatus.vue`) keeps the step number and the turn's clock.

  Used at the reply spot of `ResonaVoice.vue` (Together, Contesting) and in the
  waiting bubble of `ChatOverlay.vue` (Help). The parent sets the live region
  (not atomic, so a new call is read and the list is not read again) and the
  font size; the running row's time is hidden from it, so a ticking clock is
  not read out every second. `--ts-accent` colours the ring and the running
  time (Help: the figure's tint).
-->
<template>
  <div class="turn-steps">
    <template v-for="row in rows" :key="row.key">
      <span class="ts-n">{{ row.n ?? '' }}</span>
      <span class="ts-what">
        <span v-if="row.running" class="wait-ring ts-ring" aria-hidden="true"></span>
        <span
          v-for="(seg, i) in row.segments"
          :key="i"
          :class="`ts-${seg.tone}`"
        >{{ seg.text }}</span>
      </span>
      <span
        class="ts-time"
        :class="{ running: row.running }"
        :aria-hidden="row.running ? 'true' : undefined"
      >{{
        row.seconds === null ? '' : clock(row.seconds)
      }}</span>
    </template>
  </div>
</template>

<script setup lang="ts">
import type { PromptStepRow } from '@/composables/usePromptPhaseText'

defineProps<{ rows: PromptStepRow[] }>()

/** m:ss, as the footer writes its clock. */
function clock(seconds: number): string {
  const total = Math.max(0, Math.round(seconds))
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, '0')}`
}
</script>

<style scoped>
.turn-steps {
  display: grid;
  grid-template-columns: 1.4em minmax(0, 1fr) auto;
  column-gap: 0.65em;
  row-gap: 0.12em;
  align-items: baseline;
  text-align: left;
  color: rgba(203, 213, 225, 0.82);
}
.ts-n,
.ts-time {
  font-variant-numeric: tabular-nums;
  color: rgba(255, 255, 255, 0.42);
}
.ts-n {
  text-align: right;
}
.ts-what {
  min-width: 0;
  overflow-wrap: anywhere;
}
.ts-time {
  /* The footer clock's face (`LlmConnectionStatus.vue`). */
  font-family: 'SF Mono', 'Fira Code', ui-monospace, monospace;
  font-size: 0.93em;
  text-align: right;
  min-width: 2.6em;
}
.ts-time.running {
  color: var(--ts-accent, #90caf9);
}
.ts-kind {
  color: #cbd5e1;
}
.ts-muted {
  color: rgba(255, 255, 255, 0.42);
}
.ts-ring {
  color: var(--ts-accent, #90caf9);
  margin-inline-end: 0.45em;
}
.ts-ring::after {
  margin-inline-start: 0;
  width: 0.92em;
  height: 0.92em;
}
</style>
