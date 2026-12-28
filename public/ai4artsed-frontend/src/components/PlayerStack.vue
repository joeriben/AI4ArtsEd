<!--
  PlayerStack: what one source has made to be heard, one player under the
  next. The caller puts the newest at the head of the list, so the newest
  stands on top. Taken out of views/compare/voice_comparison.vue on
  2026-12-12, where every column kept its own recordings this way, when
  Re-enactment came to keep every song made from one set of lyrics
  (docs/ELEMENT_STRUCTURE_REGISTRY.md).

  No box around each player: the box around the stack is the caller's (a
  column, a FlowCard), and a bordered card inside a bordered box is a panel
  on a panel. The head of each player (which machine, what it said) and what
  stands under it are the caller's slots.

  `preload="none"`: Safari's default on the desktop is `auto`, so every
  player would fetch and decode its whole file the moment it is mounted. A
  stack grows with every run of a session, so after a workshop that is
  dozens of decoded recordings held at once. Nothing is loaded until play is
  pressed.

  `play` goes up: the page stops every other player on it, one sound at a
  time, and only the page knows what else on it plays.
-->
<template>
  <div class="player-stack">
    <article v-for="p in players" :key="p.id" class="ps-item">
      <header v-if="$slots.head" class="ps-head">
        <slot name="head" :player="p" />
      </header>
      <AiSign :src="p.url" at="row" />
      <audio
        :src="p.url"
        controls
        preload="none"
        :controlslist="controlsList"
        @play="emit('play', $event)"
        @contextmenu.prevent
      ></audio>
      <slot name="foot" :player="p" />
    </article>
  </div>
</template>

<script setup lang="ts" generic="T extends { id: string | number; url: string }">
import AiSign from '@/components/AiSign.vue'
withDefaults(defineProps<{ players: T[]; controlsList?: string }>(), {
  controlsList: 'nodownload',
})
const emit = defineEmits<{ play: [event: Event] }>()
defineSlots<{
  head?: (props: { player: T }) => unknown
  foot?: (props: { player: T }) => unknown
}>()
</script>

<style scoped>
.player-stack {
  display: grid;
  align-content: start;
}

/* A grid item is `min-width: auto` by default, so it grows to whatever its
   widest content asks for. With a one-line text set to `nowrap` under the
   player (Voice Comparison) a recording of a tale made this box fifteen
   thousand pixels wide: the text was clipped by the stack instead of ending
   in an ellipsis, and the stack grew a sideways scrollbar. Zero lets the
   box take the width of the stack. */
.ps-item {
  min-width: 0;
}

/* One player under the next, parted by a line. */
.ps-item + .ps-item {
  margin-top: 0.8rem;
  padding-top: 0.8rem;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
}

.ps-head {
  display: flex;
  align-items: baseline;
  gap: 0.6rem;
  flex-wrap: wrap;
  margin-bottom: 0.5rem;
}

.ps-item audio {
  width: 100%;
  height: 34px;
  /* Native controls, drawn dark. Left alone they arrive as a white bar on a
     black page and read as the loudest thing on it. */
  color-scheme: dark;
}
</style>
