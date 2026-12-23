<template>
  <!-- The frame (ground, head row, close) is OverlayFrame; the tabs and the
       body are DocumentationTabs, which the page at /dokumentation shows too. -->
  <OverlayFrame
    :model-value="modelValue"
    :title="$t('docs.title')"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <DocumentationTabs
      :initial-tab="initialTab"
      @navigate="emit('update:modelValue', false)"
    />
  </OverlayFrame>
</template>

<script setup lang="ts">
import OverlayFrame from './OverlayFrame.vue'
import DocumentationTabs from './docs/DocumentationTabs.vue'

withDefaults(
  defineProps<{
    modelValue: boolean
    initialTab?: string
  }>(),
  { initialTab: 'directory' },
)

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
}>()
</script>
