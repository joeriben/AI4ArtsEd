<!--
  ModelInfoTrigger — the small button beside a model control that opens the
  model's profile (`components/ModelSteckbrief.vue`).

  For a place that names its model in a native select, a badge or a line of
  text, where no hover card (`InfoCard` + `InfoCardFacts`) can carry the
  profile's button. 24 × 24 px, the platform's own info glyph (the one
  `ModelProvenanceCard` carries). It stands only where the models layer
  resolves `modelKey` (`useModelRegister.resolveVariantKey`); for any other id
  it is not drawn, so it never opens an empty dialog.
-->
<template>
  <button
    v-if="resolves"
    type="button"
    class="model-info-trigger"
    :title="t('modelInfo.openProfile')"
    :aria-label="t('modelInfo.openProfile')"
    @click.stop="open"
  >
    <img :src="infoIcon" alt="" aria-hidden="true" />
  </button>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import infoIcon from '@/assets/icons/info_24dp_E3E3E3_FILL0_wght400_GRAD0_opsz24.svg'
import { resolveVariantKey, useModelRegister } from '@/composables/useModelRegister'
import { openModelSteckbrief } from '@/composables/useModelSteckbrief'

const props = defineProps<{
  modelKey?: string | null
  roleId?: string | null
  activeCodingModel?: string | null
}>()

const { t } = useI18n()
// The register arrives once per session; the trigger appears with it.
useModelRegister()

const resolves = computed(() => !!resolveVariantKey(props.modelKey, props.activeCodingModel))

function open() {
  if (!props.modelKey) return
  openModelSteckbrief({
    modelKey: props.modelKey,
    roleId: props.roleId ?? null,
    activeCodingModel: props.activeCodingModel ?? null,
  })
}
</script>

<style scoped>
.model-info-trigger {
  flex: 0 0 auto;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  padding: 0;
  border: 1px solid var(--surface-3);
  border-radius: 50%;
  background: transparent;
  cursor: pointer;
  vertical-align: middle;
  transition: border-color 0.15s ease, background 0.15s ease;
}

.model-info-trigger img {
  width: 16px;
  height: 16px;
  opacity: 0.6;
}

.model-info-trigger:hover {
  border-color: var(--surface-4);
  background: var(--surface-2);
}

.model-info-trigger:hover img {
  opacity: 0.9;
}

.model-info-trigger:focus-visible {
  outline: 1px solid #7fb2ff;
  outline-offset: 1px;
}
</style>
