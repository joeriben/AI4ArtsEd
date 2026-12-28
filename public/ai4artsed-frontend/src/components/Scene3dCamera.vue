<!--
  Scene3dCamera - the camera of the 3D window (components/Scene3dEditor.vue,
  2026-12-20): its focal length, and the views it travels through
  (lib/scene3dPath.ts). A press on a view goes there. The travel plays in the
  window, or goes onto the table as a video, as the window draws it.
-->
<template>
  <div class="s3c">
    <label class="s3c-slider">
      <span>{{ t('x2xFlow.scene3d.lens') }}<b>{{ t('x2xFlow.scene3d.mm', { n: number(lens) }) }}</b></span>
      <input type="range" min="0" max="1000" :value="stepOf(lens)" :disabled="!!busy" @input="emit('lens', lensOf(+($event.target as HTMLInputElement).value))" />
    </label>

    <h3>{{ t('x2xFlow.scene3d.travel') }}</h3>
    <ol v-if="travel.stops.length" class="s3c-stops">
      <li v-for="(stop, i) in travel.stops" :key="i">
        <button type="button" class="s3c-name" :disabled="!!busy" @click="emit('go', i)">
          {{ t('x2xFlow.scene3d.stop', { n: i + 1 }) }}<span>{{ t('x2xFlow.scene3d.mm', { n: number(stop.lens) }) }}</span>
        </button>
        <button
          type="button"
          class="s3c-strike"
          :title="t('x2xFlow.scene3d.removeStop')"
          :aria-label="`${t('x2xFlow.scene3d.stop', { n: i + 1 })} · ${t('x2xFlow.scene3d.removeStop')}`"
          :disabled="!!busy"
          @click="emit('remove', i)"
        >×</button>
      </li>
    </ol>
    <p v-if="travel.stops.length < 2" class="s3c-hint">{{ t('x2xFlow.scene3d.travelHint') }}</p>
    <button type="button" class="s3c-act" :disabled="!!busy" @click="emit('add')">
      <svg viewBox="0 -960 960 960" aria-hidden="true"><path :d="DRAWING.add" /></svg>{{ t('x2xFlow.scene3d.addStop') }}
    </button>

    <label class="s3c-slider">
      <span>{{ t('x2xFlow.scene3d.travelSeconds') }}<b>{{ t('x2xFlow.scene3d.seconds', { n: travel.seconds }) }}</b></span>
      <input
        type="range"
        :min="SECONDS.least"
        :max="SECONDS.most"
        :value="travel.seconds"
        :disabled="!!busy"
        @input="emit('seconds', +($event.target as HTMLInputElement).value)"
        @change="emit('secondsSet')"
      />
    </label>

    <div class="s3c-go">
      <button v-if="busy === 'play'" type="button" class="s3c-act" @click="emit('stop')">
        <svg viewBox="0 -960 960 960" aria-hidden="true"><path :d="DRAWING.stop" /></svg>{{ t('x2xFlow.scene3d.stopTravel') }}
      </button>
      <button v-else type="button" class="s3c-act" :disabled="travel.stops.length < 2 || !!busy" @click="emit('play')">
        <svg viewBox="0 -960 960 960" aria-hidden="true"><path :d="DRAWING.play" /></svg>{{ t('x2xFlow.scene3d.playTravel') }}
      </button>
      <button v-if="busy === 'film' || busy === 'send'" type="button" class="s3c-act" @click="emit('stop')">
        <svg viewBox="0 -960 960 960" aria-hidden="true"><path :d="DRAWING.stop" /></svg>{{ t('x2xFlow.scene3d.cancelFilm') }}
      </button>
      <button v-else type="button" class="s3c-act" :disabled="travel.stops.length < 2 || !!busy" @click="emit('film')">
        <svg viewBox="0 -960 960 960" aria-hidden="true"><path :d="DRAWING.videocam" /></svg>{{ t('x2xFlow.scene3d.filmTravel') }}
      </button>
    </div>
    <p v-if="busy === 'film'" class="s3c-hint" role="status">{{ t('x2xFlow.scene3d.filming', { n: number(written * 100) }) }}</p>
    <p v-else-if="busy === 'send'" class="s3c-hint" role="status">{{ t('x2xFlow.scene3d.filmSending') }}</p>
  </div>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { LENS } from '@/composables/useScene3dView'
import { DRAWING } from '@/lib/scene3dDrawings'
import { SECONDS, type Travel } from '@/lib/scene3dPath'

defineProps<{
  /** Millimetres. */
  lens: number
  travel: Travel
  /** Whether the camera travels in the window or into a video, or the video is
   *  on its way to the table. */
  busy: 'play' | 'film' | 'send' | null
  /** How much of the video is written, from 0 to 1. */
  written: number
}>()
const emit = defineEmits<{
  lens: [mm: number]
  add: []
  go: [index: number]
  remove: [index: number]
  seconds: [seconds: number]
  secondsSet: []
  play: []
  film: []
  stop: []
}>()
const { t, locale } = useI18n()

const number = (n: number) => new Intl.NumberFormat(locale.value, { maximumFractionDigits: 0 }).format(n)
/** The slider runs along the logarithm: from 12 to 24 millimetres is as far as
 *  from 100 to 200. */
const SPAN = Math.log(LENS.most / LENS.least)
const stepOf = (mm: number) => Math.round((Math.log(mm / LENS.least) / SPAN) * 1000)
const lensOf = (step: number) => Math.round(LENS.least * Math.exp((step / 1000) * SPAN))
</script>

<style scoped>
.s3c { display: grid; gap: 10px; }
.s3c h3 { margin: 6px 0 0; font-size: inherit; font-weight: 600; color: rgba(255, 255, 255, 0.85); }
.s3c-slider { display: grid; gap: 4px; color: rgba(255, 255, 255, 0.7); }
.s3c-slider span { display: flex; justify-content: space-between; gap: 8px; }
.s3c-slider b { font-weight: 400; color: #fff; font-variant-numeric: tabular-nums; }
.s3c-slider input { width: 100%; accent-color: #ffb300; }
.s3c-stops { list-style: none; margin: 0; padding: 0; }
.s3c-stops li { display: flex; align-items: center; border-radius: 6px; }
.s3c-stops li:hover { background: rgba(255, 255, 255, 0.06); }
.s3c button { font: inherit; color: inherit; background: none; border: 0; padding: 0; cursor: pointer; }
.s3c button:disabled { opacity: 0.45; cursor: default; }
.s3c-name {
  flex: 1; min-width: 0; min-height: 36px; padding: 4px 8px !important; display: flex; justify-content: space-between; gap: 8px;
  text-align: start; color: rgba(255, 255, 255, 0.85) !important;
}
.s3c-name span { color: rgba(255, 255, 255, 0.55); font-variant-numeric: tabular-nums; }
.s3c-strike { flex: none; width: 36px; height: 36px; font-size: 1.1rem !important; line-height: 1; color: rgba(255, 255, 255, 0.5) !important; }
.s3c-strike:hover { color: #fff !important; }
.s3c-hint { margin: 0; color: rgba(255, 255, 255, 0.55); font-size: var(--flow-fs-sub); }
.s3c-act {
  display: flex; align-items: center; gap: 8px; min-height: 36px; padding: 0 10px !important; justify-self: start;
  border: 1px solid rgba(255, 255, 255, 0.16) !important; border-radius: 7px;
}
.s3c-act:not(:disabled):hover { background: rgba(255, 255, 255, 0.08) !important; }
.s3c-act svg { width: 18px; height: 18px; fill: currentColor; flex: none; }
.s3c-go { display: flex; flex-wrap: wrap; gap: 8px; }
</style>
