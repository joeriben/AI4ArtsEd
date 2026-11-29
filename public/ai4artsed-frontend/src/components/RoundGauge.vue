<!--
  RoundGauge — one reading on a round dial: a needle over an arc, the numbers
  that matter as marks, and the name and the value under it.

  Built 2026-11-22 for the Dahl machine of the live text
  (views/live_text_dahl.vue), whose console carries a chapter-counter, a
  pace-indicator and a passion-gauge. The needle sweeps 240 degrees from `min`
  to `max`; a value beyond either end holds it at that end, and the value under
  the dial says the real number. `value` null is a gauge with nothing to read:
  the needle rests at `min` and the dial dims.
-->
<template>
  <figure class="rg" :class="{ idle: value === null }">
    <svg viewBox="0 0 120 90" role="img" :aria-label="valueText ? `${label}: ${valueText}` : label">
      <path class="rg-arc" :d="ARC" />
      <g v-for="m in placed" :key="m.value">
        <line class="rg-tick" :x1="m.x1" :y1="m.y1" :x2="m.x2" :y2="m.y2" />
        <text v-if="m.label" class="rg-mark" :x="m.tx" :y="m.ty">{{ m.label }}</text>
      </g>
      <g class="rg-needle" :style="{ transform: `rotate(${angle}deg)` }">
        <line x1="60" y1="64" x2="60" y2="18" />
      </g>
      <circle class="rg-hub" cx="60" cy="60" r="4.5" />
    </svg>
    <figcaption>
      <span class="rg-label">{{ label }}</span>
      <b class="rg-value">{{ valueText || '—' }}</b>
    </figcaption>
  </figure>
</template>

<script setup lang="ts">
import { computed } from 'vue'

export interface GaugeMark {
  value: number
  /** What stands beside the tick; a tick alone where it is empty. */
  label?: string
}

const props = withDefaults(defineProps<{
  value: number | null
  min: number
  max: number
  label: string
  valueText?: string
  marks?: GaugeMark[]
}>(), {
  valueText: '',
  marks: () => [],
})

const SWEEP = 240
const CX = 60
const CY = 60
const R = 46

function point(deg: number, r: number): [number, number] {
  const a = (deg * Math.PI) / 180
  return [CX + r * Math.sin(a), CY - r * Math.cos(a)]
}

function angleOf(v: number): number {
  const span = props.max - props.min
  const f = span > 0 ? (v - props.min) / span : 0
  return -SWEEP / 2 + SWEEP * Math.min(1, Math.max(0, f))
}

const [sx, sy] = point(-SWEEP / 2, R)
const [ex, ey] = point(SWEEP / 2, R)
const ARC = `M ${sx.toFixed(2)} ${sy.toFixed(2)} A ${R} ${R} 0 1 1 ${ex.toFixed(2)} ${ey.toFixed(2)}`

const placed = computed(() => props.marks.map((m) => {
  const deg = angleOf(m.value)
  const [x1, y1] = point(deg, R)
  const [x2, y2] = point(deg, R - 7)
  const [tx, ty] = point(deg, R - 16)
  return { value: m.value, label: m.label ?? '', x1, y1, x2, y2, tx, ty: ty + 3 }
}))

const angle = computed(() => angleOf(props.value ?? props.min))
</script>

<style scoped>
.rg {
  margin: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  padding: 8px 6px 6px;
  border-radius: 50% 50% 12px 12px;
  background: var(--surface-2);
  border: 1px solid var(--surface-4);
  min-width: 0;
}

svg { width: 100%; max-width: 132px; display: block; }

.rg-arc {
  fill: none;
  stroke: rgba(255, 255, 255, 0.35);
  stroke-width: 2;
}
.rg-tick { stroke: rgba(255, 255, 255, 0.55); stroke-width: 1.5; }
.rg-mark {
  fill: rgba(255, 255, 255, 0.6);
  font-size: 9px;
  text-anchor: middle;
  font-variant-numeric: tabular-nums;
}

/* The needle turns about the hub; a new value is reached in a short swing. */
.rg-needle {
  transform-box: view-box;
  transform-origin: 60px 60px;
  transition: transform 0.35s ease-out;
}
.rg-needle line {
  stroke: rgba(255, 179, 0, 0.95);
  stroke-width: 2.2;
  stroke-linecap: round;
}
.rg-hub { fill: rgba(255, 255, 255, 0.8); }

.idle .rg-needle line { stroke: rgba(255, 255, 255, 0.3); }

figcaption {
  display: flex;
  flex-direction: column;
  align-items: center;
  line-height: 1.2;
}
.rg-label { font-size: 0.72rem; color: rgba(255, 255, 255, 0.75); }
.rg-value {
  font-size: 0.78rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: rgba(255, 255, 255, 0.92);
}
.idle .rg-value { color: rgba(255, 255, 255, 0.45); }
</style>
