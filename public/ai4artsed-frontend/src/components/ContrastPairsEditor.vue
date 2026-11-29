<!--
  ContrastPairsEditor - the contrast pairs of an axis, as rows of two fields.

  Lifted out of views/latent_lab/representation_engineering.vue when the live
  text surface (views/live_text.vue) needed the pairs of an axis as well; both
  read through here (docs/ELEMENT_STRUCTURE_REGISTRY.md, `ContrastPairsEditor`).

  Two equally built fields differing in ONE feature: the platform's
  `.bias-pair`/`.bias-side`. Three tracks: the row's number, the two fields, and
  the one control that acts on the PAIR - a button gets a track instead of being
  hung outside the box, where at `right: -22px` it stood in the gap between two
  columns.

  What stands around the pairs stays the surface's: the ready sets above them
  and the drawing below. The array travels by `v-model` and is never changed in
  place; `max` is the ceiling, and the button that adds one is gone at it.
-->
<template>
  <div class="cpe">
    <div
      v-for="(pair, idx) in modelValue"
      :key="idx"
      class="bias-pair"
    >
      <b class="re-pair-n">{{ idx + 1 }}</b>
      <div class="bias-side">
        <input
          :value="pair.positive"
          type="text"
          class="re-field"
          :disabled="disabled"
          :placeholder="positivePlaceholder ?? t('latentLab.textLab.repeng.positivePlaceholder')"
          @compositionstart="composing = true"
          @compositionend="composing = false; onInput(idx, 'positive', $event)"
          @input="onInput(idx, 'positive', $event)"
        />
      </div>
      <div class="bias-side">
        <input
          :value="pair.negative"
          type="text"
          class="re-field"
          :disabled="disabled"
          :placeholder="negativePlaceholder ?? t('latentLab.textLab.repeng.negativePlaceholder')"
          @compositionstart="composing = true"
          @compositionend="composing = false; onInput(idx, 'negative', $event)"
          @input="onInput(idx, 'negative', $event)"
        />
      </div>
      <button
        v-if="modelValue.length > 1 || removable"
        class="re-drop"
        :disabled="disabled"
        :title="t('latentLab.textLab.repeng.removePair')"
        @click="drop(idx)"
      >&#x2715;</button>
    </div>

    <button
      v-if="modelValue.length < max"
      ref="addButton"
      class="re-add"
      :disabled="disabled"
      @click="add"
    >
      + {{ t('latentLab.textLab.repeng.addPair') }}
    </button>
  </div>
</template>

<script setup lang="ts">
import { nextTick, ref } from 'vue'
import { useI18n } from 'vue-i18n'

export interface ContrastPair { positive: string; negative: string }

const props = withDefaults(defineProps<{
  modelValue: ContrastPair[]
  max: number
  disabled?: boolean
  /** The last pair may be removed too. Representation Engineering keeps one. */
  removable?: boolean
  /** What the two fields say while empty: which side is the pole the axis
      points to. Representation Engineering's true/false sentences otherwise. */
  positivePlaceholder?: string
  negativePlaceholder?: string
}>(), { disabled: false, removable: false, positivePlaceholder: undefined, negativePlaceholder: undefined })

const emit = defineEmits<{ 'update:modelValue': [pairs: ContrastPair[]] }>()

const { t } = useI18n()

// What `v-model` on the field did before the lift, kept: nothing is sent while
// an input method is still composing a character (dead keys, Korean, Chinese),
// and a value that did not change is no change - the surface clears its reading
// on every new array.
const composing = ref(false)
const addButton = ref<HTMLButtonElement | null>(null)

function onInput(idx: number, side: keyof ContrastPair, e: Event) {
  if (composing.value) return
  const value = (e.target as HTMLInputElement).value
  if (props.modelValue[idx]?.[side] === value) return
  emit('update:modelValue', props.modelValue.map((p, i) => (i === idx ? { ...p, [side]: value } : p)))
}
function add() {
  if (props.modelValue.length >= props.max) return
  emit('update:modelValue', [...props.modelValue, { positive: '', negative: '' }])
}
function drop(idx: number) {
  const rest = props.modelValue.filter((_, i) => i !== idx)
  emit('update:modelValue', rest)
  // The last pair gone (only where `removable`): its row and the focused button
  // with it; the focus goes to the button that adds one, not to the page.
  if (rest.length === 0) void nextTick(() => addButton.value?.focus())
}
</script>

<style scoped>
.cpe { display: flex; flex-direction: column; gap: 8px; }

.re-field {
  width: 100%;
  background: var(--surface-2);
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 8px;
  padding: 9px 12px;
  color: rgba(255, 255, 255, 0.88);
  font-family: inherit;
  font-size: var(--flow-fs-body);
}
.re-field:disabled { opacity: 0.55; }

.bias-pair {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  gap: 6px 6px;
}
.bias-side { grid-column: 2; min-width: 0; }

.re-pair-n {
  grid-column: 1;
  grid-row: 1 / span 2;
  align-self: center;
  padding-right: 5px;
  font-size: 10px;
  font-weight: 400;
  color: rgb(255 255 255 / 0.4);
}

.re-drop,
.re-add {
  background: none;
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 6px;
  color: rgba(255, 255, 255, 0.45);
  font-family: inherit;
  font-size: var(--flow-fs-hint);
  cursor: pointer;
}
.re-drop {
  grid-column: 3;
  grid-row: 1 / span 2;
  align-self: center;
  width: 20px;
  height: 20px;
  border: none;
  line-height: 1;
  padding: 0;
}
.re-add { align-self: flex-start; padding: 5px 10px; }
.re-drop:hover,
.re-add:hover { color: rgba(255, 255, 255, 0.75); }
.re-drop:disabled,
.re-add:disabled { opacity: 0.4; cursor: default; }
</style>
