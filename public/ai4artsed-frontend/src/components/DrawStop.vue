<!--
  DrawStop — one value on a console, moved up or down in a slot, as an organ
  stop is pulled out or pushed in.

  Built 2026-11-22 for the Dahl machine of the live text
  (views/live_text_dahl.vue), whose operator plays "a battery of labelled
  stops", pulling or pushing them. As a stop the value runs from -1 at the
  bottom to 1 at the top and rests at 0 in the middle, which carries a mark.
  As a pedal (`pedal`) it runs from 0 at rest to 1 trodden down: the same
  slot, upside down, with a plate for a knob.

  The value is a native range input set upright (`writing-mode`), so pointer,
  touch and the arrow keys work as on every other axis of the platform; what
  differs from `MarkedSlider` is the upright slot and the knob, not the input.
  The word stands above the slot, the value under it.
-->
<template>
  <div class="ds" :class="{ pedal }">
    <span class="ds-word">{{ label }}</span>
    <div class="ds-slot">
      <span v-if="!pedal" class="ds-rest" aria-hidden="true" />
      <input
        class="ds-range"
        type="range"
        :min="pedal ? 0 : -1"
        :max="1"
        :step="step"
        :value="modelValue"
        :disabled="disabled"
        :aria-label="label"
        :aria-valuetext="valueText || undefined"
        @input="onInput"
      />
    </div>
    <span class="ds-value">{{ valueText }}</span>
  </div>
</template>

<script setup lang="ts">
import { nextTick } from 'vue'

const props = withDefaults(defineProps<{
  modelValue: number
  label: string
  /** The value in words or digits, under the slot and for a screen reader. */
  valueText?: string
  /** 0 at rest, 1 trodden down, instead of -1 below to 1 above. */
  pedal?: boolean
  step?: number
  disabled?: boolean
}>(), {
  valueText: '',
  pedal: false,
  step: 0.01,
  disabled: false,
})

const emit = defineEmits<{ 'update:modelValue': [value: number] }>()

function onInput(e: Event) {
  const el = e.target as HTMLInputElement
  emit('update:modelValue', Number(el.value))
  // A consumer that clamps or rounds would leave the knob where the finger
  // left it; it is put back on the value (as MarkedSlider does).
  void nextTick(() => { el.value = String(props.modelValue) })
}
</script>

<style scoped>
.ds {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  min-width: 0;
}

.ds-word {
  font-size: 0.72rem;
  line-height: 1.2;
  color: rgba(255, 255, 255, 0.85);
  text-align: center;
  overflow-wrap: anywhere;
  hyphens: auto;
  -webkit-hyphens: auto;
  min-height: 2.4em;
  display: flex;
  align-items: flex-end;
}

/* The groove the knob runs in. */
.ds-slot {
  position: relative;
  width: 32px;
  height: var(--ds-height, 128px);
  display: flex;
  justify-content: center;
}
.ds-slot::before {
  content: '';
  position: absolute;
  top: 6px;
  bottom: 6px;
  left: 50%;
  width: 6px;
  transform: translateX(-50%);
  border-radius: 3px;
  background: var(--surface-1);
  box-shadow: inset 0 1px 3px rgba(0, 0, 0, 0.7);
  border: 1px solid var(--surface-4);
}

/* The rest of a stop, half way. */
.ds-rest {
  position: absolute;
  top: 50%;
  left: 4px;
  right: 4px;
  height: 1px;
  background: rgba(255, 255, 255, 0.35);
}

/* Upright: a stop rises toward 1, a pedal goes down toward it. */
.ds-range {
  -webkit-appearance: none;
  appearance: none;
  position: relative;
  writing-mode: vertical-lr;
  direction: rtl;
  width: 32px;
  height: 100%;
  margin: 0;
  background: transparent;
  cursor: pointer;
}
.pedal .ds-range { direction: ltr; }

.ds-range::-webkit-slider-runnable-track { background: transparent; }
.ds-range::-moz-range-track { background: transparent; }

/* The knob of a stop: a round face, like the head of an organ stop. */
.ds-range::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 26px;
  height: 26px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.85);
  border: 2px solid var(--surface-4);
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.6);
  cursor: grab;
}
.ds-range::-moz-range-thumb {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.85);
  border: 2px solid var(--surface-4);
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.6);
  cursor: grab;
}

/* The plate of a pedal. */
.pedal .ds-range::-webkit-slider-thumb {
  width: 30px;
  height: 14px;
  border-radius: 3px;
  background: rgba(255, 255, 255, 0.7);
}
.pedal .ds-range::-moz-range-thumb {
  width: 26px;
  height: 10px;
  border-radius: 3px;
  background: rgba(255, 255, 255, 0.7);
}

.ds-range:focus-visible { outline: 2px solid rgba(255, 255, 255, 0.6); outline-offset: 2px; }
.ds-range:disabled { cursor: default; }
.ds-range:disabled::-webkit-slider-thumb { background: var(--surface-4); cursor: default; }
.ds-range:disabled::-moz-range-thumb { background: var(--surface-4); cursor: default; }

.ds-value {
  font-size: 0.7rem;
  font-variant-numeric: tabular-nums;
  color: rgba(255, 255, 255, 0.6);
  min-height: 1.2em;
}
</style>
