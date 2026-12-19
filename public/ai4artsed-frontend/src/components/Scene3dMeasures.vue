<!--
  Scene3dMeasures - the selected piece of the 3D window in numbers
  (components/Scene3dEditor.vue, 2026-12-16): its name, where it is, how it is
  turned and how large it is. A number takes effect with Enter or on leaving its
  field. A sheet has no depth, and its field takes none. The colours are those
  of the handles in the scene: red x, green y, blue z.
-->
<template>
  <div class="s3m">
    <label class="s3m-name">
      {{ t('x2xFlow.scene3d.name') }}
      <input type="text" :value="name" @change="onName" @keydown.enter="leave" />
    </label>
    <fieldset v-for="row in rows" :key="row.key">
      <legend>{{ t(row.label) }} <i>{{ row.unit }}</i></legend>
      <label v-for="(value, axis) in row.values" :key="axis" :class="AXES[axis]">
        <span>{{ AXES[axis] }}</span>
        <input type="number" inputmode="decimal" step="any" :value="value" :disabled="row.key === 'size' && !value" :aria-label="`${t(row.label)} ${AXES[axis]}`" @change="onNumber(row.key, axis, $event)" @keydown.enter="leave" />
      </label>
    </fieldset>
    <label class="s3m-check">
      <input v-model="together" type="checkbox" />
      {{ t('x2xFlow.scene3d.proportions') }}
    </label>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import type { Pose } from '@/composables/useScene3dStage'

const props = defineProps<{ name: string; pose: Pose }>()
const emit = defineEmits<{ rename: [name: string]; set: [to: Partial<Pose>] }>()
const { t } = useI18n()

const AXES = ['x', 'y', 'z'] as const
/** A size keeps its proportions while this is on. */
const together = ref(true)

const tidy = (n: number) => Math.round(n * 10) / 10 || 0
const rows = computed(() => [
  { key: 'at' as const, label: 'x2xFlow.scene3d.position', unit: 'cm', values: props.pose.at.map((n) => tidy(n * 100)) },
  { key: 'turn' as const, label: 'x2xFlow.scene3d.rotation', unit: '°', values: props.pose.turn.map(tidy) },
  { key: 'size' as const, label: 'x2xFlow.scene3d.dimensions', unit: 'cm', values: props.pose.size.map((n) => tidy(n * 100)) },
])

const leave = (e: KeyboardEvent) => (e.target as HTMLElement).blur()

function onName(e: Event) {
  const field = e.target as HTMLInputElement
  const name = field.value.trim()
  if (name && name !== props.name) emit('rename', name)
  else field.value = props.name
}

function onNumber(key: keyof Pose, axis: number, e: Event) {
  const field = e.target as HTMLInputElement
  const shown = rows.value.find((row) => row.key === key)!.values[axis]!
  const given = field.valueAsNumber
  const ok = Number.isFinite(given) && (key === 'turn' || Math.abs(given) <= 3000) && (key !== 'size' || given > 0)
  if (!ok || given === shown) {
    field.value = String(shown)
    return
  }
  const value = key === 'turn' ? given : given / 100
  const to = [...props.pose[key]] as Pose['at']
  if (key === 'size' && together.value && to[axis]! > 1e-6) {
    const times = value / to[axis]!
    emit('set', { size: to.map((n) => n * times) as Pose['size'] })
    return
  }
  to[axis] = value
  emit('set', { [key]: to })
}
</script>

<style scoped>
.s3m { display: grid; gap: 12px; }
.s3m label { color: rgba(255, 255, 255, 0.7); }
.s3m-name { display: grid; gap: 4px; }
.s3m fieldset { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; margin: 0; padding: 0; border: 0; }
.s3m legend { padding: 0 0 4px; color: rgba(255, 255, 255, 0.7); }
.s3m legend i { font-style: normal; color: rgba(255, 255, 255, 0.45); }
.s3m fieldset label { display: flex; align-items: center; gap: 5px; min-width: 0; }
.s3m fieldset span { flex: none; font-weight: 600; }
.s3m .x span { color: #ff7b72; }
.s3m .y span { color: #7ee787; }
.s3m .z span { color: #79b8ff; }
.s3m input:not([type='checkbox']) {
  width: 100%; min-width: 0; min-height: 34px; padding: 4px 6px; font: inherit;
  color: rgba(255, 255, 255, 0.92); background: var(--surface-1);
  border: 1px solid rgba(255, 255, 255, 0.16); border-radius: 6px; appearance: textfield;
}
.s3m input::-webkit-inner-spin-button, .s3m input::-webkit-outer-spin-button { appearance: none; margin: 0; }
.s3m input:disabled { opacity: 0.45; }
.s3m input:focus { outline: none; border-color: #ffb300; }
.s3m-check { display: flex; align-items: center; gap: 8px; min-height: 32px; }
.s3m-check input { accent-color: #ffb300; width: 16px; height: 16px; }
</style>
