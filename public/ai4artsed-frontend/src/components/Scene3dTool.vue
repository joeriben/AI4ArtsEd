<!--
  Scene3dTool - one button of the tool bars of the 3D window
  (components/Scene3dEditor.vue, 2026-12-19): a drawing, and beside it, when the
  pointer rests on it or a finger holds it, the card that says its name, its key
  and what it is for (components/InfoCard.vue, composables/useInfoCard.ts). The
  card belongs to the window, which has one for all of them. A button that cannot
  be pressed yet says it as well.
-->
<template>
  <span
    class="s3t"
    @pointerenter="card.enter(tool, $event)"
    @pointerleave="card.leave"
    @pointerdown="card.down(tool, $event)"
    @pointerup="card.up"
    @pointercancel="card.up"
  >
    <button
      type="button"
      :class="{ on: tool.on?.() }"
      :aria-label="t(tool.label)"
      :aria-pressed="tool.on?.()"
      :disabled="off || tool.off?.()"
      @click="press"
    ><svg viewBox="0 -960 960 960" aria-hidden="true"><path :d="DRAWING[tool.name]" /></svg></button>
  </span>
</template>

<script lang="ts">
import type { DrawingName } from '@/lib/scene3dDrawings'

export interface Tool3d {
  name: DrawingName
  /** Its name, by the key of the text. */
  label: string
  key?: string
  press: () => void
  on?: () => boolean
  off?: () => boolean
}
</script>

<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import type { useInfoCard } from '@/composables/useInfoCard'
import { DRAWING } from '@/lib/scene3dDrawings'

const props = defineProps<{
  tool: Tool3d
  /** The card of the window. */
  card: ReturnType<typeof useInfoCard<Tool3d>>
  off?: boolean
}>()
const { t } = useI18n()

function press() {
  // The click that ends a long press belongs to the card it opened.
  if (props.card.consumePress()) return
  props.card.close()
  props.tool.press()
}
</script>

<style scoped>
.s3t { display: block; }
/* The card comes up over a button that cannot be pressed: the pointer has to
   reach what is around it. */
button {
  width: var(--s3t-wide, 44px); height: 44px; display: grid; place-items: center; padding: 0;
  font: inherit; background: none; border: 0; border-radius: 7px; color: rgba(255, 255, 255, 0.65); cursor: pointer;
  -webkit-touch-callout: none;
}
button:hover { background: rgba(255, 255, 255, 0.08); color: #fff; }
button.on { background: rgba(255, 179, 0, 0.16); color: #ffb300; }
button:disabled { opacity: 0.3; background: none; pointer-events: none; }
button:focus-visible { outline: 2px solid #ffb300; outline-offset: -2px; }
svg { display: block; width: 20px; height: 20px; fill: currentColor; }
</style>
