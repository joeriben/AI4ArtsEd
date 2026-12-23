<!--
  ModelName — the name of a model, with the card that says what it is.

  The name itself is what opens the card: a pointer resting on it, the keyboard
  focus, a tap or a long press. No sign stands beside it. The card is drawn by
  the one layer of the platform (`components/ModelNameLayer.vue`), which reads
  the model and its role off the two data attributes; inside an `<svg>` the same
  attributes stand on the `<text>` (`components/ModelAxisLabel.vue`).

  For every place that knows WHICH model it names. A name in running text needs
  nothing: the layer finds it there by itself.
-->
<template>
  <span
    class="model-name"
    :data-model-key="modelKey"
    :data-model-role="roleId || undefined"
    :tabindex="still ? undefined : 0"
  ><slot>{{ label }}</slot></span>
</template>

<script setup lang="ts">
defineProps<{
  /** The model as the surface holds it: a variant key, an output config, a
   *  repository or a provider route (`useModelRegister.resolveVariantKey`). */
  modelKey: string
  label?: string
  /** The technical role the model takes here, shown first in its profile. */
  roleId?: string | null
  /** The name stands inside a control that takes the focus itself. */
  still?: boolean
}>()
</script>

<style scoped>
.model-name {
  cursor: help;
  -webkit-touch-callout: none;
}

.model-name:focus-visible {
  outline: 1px solid #7fb2ff;
  outline-offset: 2px;
  border-radius: 2px;
}
</style>
