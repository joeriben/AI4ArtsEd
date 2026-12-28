<!--
  The quick guide: one window over the page, opened and closed by the question
  mark in the header (App.vue), where the documentation stood until 2026-12-23.

  It is reading matter and nothing else. Questions are answered by help, which
  is the mask in the header with its conversation (ChatOverlay.vue): the two are
  separate, neither opens the other, and this window starts out beside the
  conversation where that is open and leaves room enough.

  The window lies ON the page and never narrows or moves it: whoever wants to
  see what is under it moves it by its title bar or changes its size at any
  edge (composables/useFloatingWindow.ts). Place, size and text size are kept on
  the machine. It never opens by itself.
-->
<template>
  <div
    v-if="open"
    class="guide-window"
    :style="windowStyle"
    role="dialog"
    :aria-label="t('trashy.quickGuideTab')"
    @keydown.esc.stop="open = false"
  >
    <div class="guide-frame">
      <div class="guide-head" @pointerdown="floating.startMove" @dblclick="onHeadDoubleClick">
        <span class="guide-title">
          <strong>{{ t('trashy.quickGuideTab') }}</strong>
          <span v-if="placeName" class="guide-place">{{ placeName }}</span>
        </span>
        <span class="guide-tools">
          <button
            type="button"
            class="guide-tool"
            :disabled="textStep === 0"
            :title="t('trashy.textSmaller')"
            :aria-label="t('trashy.textSmaller')"
            @click="setTextStep(textStep - 1)"
          ><span class="text-small" dir="ltr" aria-hidden="true">A−</span></button>
          <button
            type="button"
            class="guide-tool"
            :disabled="textStep === TEXT_SCALES.length - 1"
            :title="t('trashy.textLarger')"
            :aria-label="t('trashy.textLarger')"
            @click="setTextStep(textStep + 1)"
          ><span class="text-large" dir="ltr" aria-hidden="true">A+</span></button>
          <button
            type="button"
            class="guide-tool"
            :title="t('trashy.closeTooltip')"
            :aria-label="t('trashy.closeTooltip')"
            @click="open = false"
          >
            <svg viewBox="0 -960 960 960" width="24" height="24" fill="currentColor" aria-hidden="true">
              <path d="m256-200-56-56 224-224-224-224 56-56 224 224 224-224 56 56-224 224 224 224-56 56-224-224-224 224Z" />
            </svg>
          </button>
        </span>
      </div>

      <div :key="route.path" class="guide-pane" :style="textStyle">
        <HelpGuide :place="place" @go="goFromGuide" />
      </div>
    </div>

    <!-- After the frame, so they lie over its edge; the frame clips its corners
         and they reach a little beyond it. -->
    <div
      v-for="edge in WINDOW_EDGES"
      :key="edge"
      class="guide-edge"
      :class="`edge-${edge}`"
      @pointerdown="floating.startResize(edge, $event)"
    ></div>
    <span class="guide-grip" aria-hidden="true"></span>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, nextTick, watch, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import HelpGuide from './HelpGuide.vue'
import { useFloatingWindow, WINDOW_EDGES } from '../../composables/useFloatingWindow'
import { guideFor, pickText } from '../../lib/helpPlaces'

const open = defineModel<boolean>({ default: false })

const { t, locale } = useI18n()
const route = useRoute()
const router = useRouter()

const place = computed(() => guideFor(route.path || '/'))
const placeName = computed(() =>
  route.path === '/' ? '' : pickText(place.value?.title, locale.value),
)

// ---------- Place and size ----------

const MARGIN = 8

/** The lower edge of the platform's header: the window does not go above it. */
const headerBottom = ref(0)
/** The lower edge of what runs under the header over the whole width: in the
 *  Latent Lab and on the canvas the bar of the surface. The window starts out
 *  below it and may be moved over it. */
const roomTop = ref(0)
/** The conversation of help, where it is open (ChatOverlay.vue). */
const conversation = ref<DOMRect | null>(null)

function measureRoom(): void {
  const bottomOf = (selector: string): number =>
    Math.round(document.querySelector(selector)?.getBoundingClientRect().bottom ?? 0)
  headerBottom.value = Math.max(0, bottomOf('.app-header'))
  roomTop.value = Math.max(headerBottom.value, bottomOf('.shell-bar'))
  conversation.value = document.querySelector('.chat-window')?.getBoundingClientRect() ?? null
}

const floating = useFloatingWindow({
  storageKey: 'quick-guide-window',
  minWidth: 320,
  minHeight: 280,
  margin: MARGIN,
  ceiling: headerBottom,
  initial: (view) => {
    // Wide enough for the two columns of a page of the quick guide.
    const width = Math.min(1040, Math.max(760, Math.round(view.width * 0.7)))
    const rightToLeft = document.documentElement.dir === 'rtl'
    const top = roomTop.value + MARGIN
    const edge = 16
    // From the end of the page inwards, and beside the conversation of help
    // where that leaves room enough to read; otherwise it lies under it.
    const beside = conversation.value
      ? (rightToLeft ? conversation.value.left : view.width - conversation.value.right) - edge - MARGIN
      : 0
    const fitting = beside >= 400
      ? Math.min(width, beside)
      : Math.min(width, view.width - edge - MARGIN)
    return {
      width: fitting,
      height: Math.min(860, view.height - top - 32),
      left: rightToLeft ? edge : view.width - edge - fitting,
      top,
    }
  },
})

const windowStyle = computed(() => ({
  left: `${floating.box.value.left}px`,
  top: `${floating.box.value.top}px`,
  width: `${floating.box.value.width}px`,
  height: `${floating.box.value.height}px`,
}))

function onHeadDoubleClick(event: MouseEvent): void {
  if ((event.target as HTMLElement).closest('button')) return
  measureRoom()
  floating.reset()
}

watch(open, (now) => { if (now) measureRoom() }, { flush: 'sync', immediate: true })
onMounted(() => window.addEventListener('resize', measureRoom))
onUnmounted(() => window.removeEventListener('resize', measureRoom))

// ---------- The size of the text ----------

const TEXT_SCALES = [0.85, 1, 1.15, 1.3, 1.5, 1.75, 2] as const
const TEXT_STORAGE_KEY = 'help-text-scale'
const textStep = ref(readTextStep())

function readTextStep(): number {
  const kept = TEXT_SCALES.indexOf(Number(localStorage.getItem(TEXT_STORAGE_KEY)) as 1)
  return kept >= 0 ? kept : 1
}

function setTextStep(step: number): void {
  textStep.value = Math.max(0, Math.min(TEXT_SCALES.length - 1, step))
  try {
    localStorage.setItem(TEXT_STORAGE_KEY, String(TEXT_SCALES[textStep.value]))
  } catch {
    // Storage refused the write: the size holds for this visit.
  }
}

// `zoom` and not a font size: the figure of a page grows with its text, and the
// lines have to break anew at the width of the window.
const textStyle = computed(() => ({ zoom: TEXT_SCALES[textStep.value] }))

// ---------- Leading somewhere ----------

/** A press inside the window is leading somewhere. The window stays open on the
 *  way and shows that place's page. By every other way it closes with the page
 *  it was opened on. */
let onTheWay = false

async function goFromGuide(path: string): Promise<void> {
  onTheWay = true
  await router.push(path)
  await nextTick()
  onTheWay = false
}

watch(() => route.path, () => {
  if (!onTheWay) open.value = false
})
</script>

<style scoped>
/* Over the page, under the header with its menus (1000/1001), under the layers
   that cover the page (OverlayFrame, 2000) and under help (ChatOverlay, 10000). */
.guide-window {
  position: fixed;
  z-index: 990;
}

.guide-frame {
  width: 100%;
  height: 100%;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: var(--bg-base);
  border: 1px solid var(--surface-4);
  border-radius: 10px;
  box-shadow: 0 10px 32px rgba(0, 0, 0, 0.6);
}

.guide-head {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.35rem 0.4rem 0.35rem 1.1rem;
  background: var(--surface-3);
  cursor: move;
  user-select: none;
  touch-action: none;
}

[dir='rtl'] .guide-head {
  padding: 0.35rem 1.1rem 0.35rem 0.4rem;
}

.guide-title {
  display: flex;
  align-items: baseline;
  gap: 0.6rem;
  min-width: 0;
  color: #ffffff;
  font-size: 1.1rem;
}

.guide-title strong {
  font-weight: 600;
}

.guide-place {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 1rem;
  color: rgba(255, 255, 255, 0.7);
}

.guide-tools {
  display: flex;
  flex-shrink: 0;
  gap: 0.15rem;
}

.guide-tool {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  padding: 0;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: rgba(255, 255, 255, 0.85);
  font: inherit;
  font-weight: 600;
  cursor: pointer;
}

.guide-tool:hover:not(:disabled) {
  background: var(--surface-4);
  color: #ffffff;
}

.guide-tool:disabled {
  opacity: 0.35;
  cursor: default;
}

.guide-tool:focus-visible {
  outline: 2px solid #ffffff;
  outline-offset: -2px;
}

.text-small {
  font-size: 0.9rem;
}

.text-large {
  font-size: 1.2rem;
}

.guide-pane {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
}

/* ---------- the edges a hand takes ---------- */
.guide-edge {
  position: absolute;
  touch-action: none;
}

.edge-n,
.edge-s {
  inset-inline: 14px;
  height: 10px;
  cursor: ns-resize;
}

.edge-e,
.edge-w {
  inset-block: 14px;
  width: 10px;
  cursor: ew-resize;
}

.edge-n { top: -6px; }
.edge-s { bottom: -6px; }
.edge-e { right: -6px; }
.edge-w { left: -6px; }

.edge-ne,
.edge-nw,
.edge-se,
.edge-sw {
  width: 24px;
  height: 24px;
}

.edge-ne { top: -10px; right: -10px; cursor: nesw-resize; }
.edge-nw { top: -10px; left: -10px; cursor: nwse-resize; }
.edge-se { bottom: -8px; right: -8px; cursor: nwse-resize; }
.edge-sw { bottom: -10px; left: -10px; cursor: nesw-resize; }

/* Two strokes in the corner: the window can be made larger here. */
.guide-grip {
  position: absolute;
  right: 3px;
  bottom: 3px;
  width: 12px;
  height: 12px;
  pointer-events: none;
  background: linear-gradient(
    135deg,
    transparent 0 50%,
    rgba(255, 255, 255, 0.55) 50% 60%,
    transparent 60% 75%,
    rgba(255, 255, 255, 0.55) 75% 85%,
    transparent 85%
  );
}
</style>
