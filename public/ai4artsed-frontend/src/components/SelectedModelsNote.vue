<!--
  SelectedModelsNote — the models a comparison is running, inside its
  `.lab-note` (assets/flow-stage.css).

  One entry per model the models layer knows (`profileFor`), in the order the
  surface hands them in, each model once: its name, one line of facts (maker ·
  year · openness of the weights), the one sentence the layer holds about it
  (`variant_note`, else the family's `maker_purpose`), and the button to its
  profile (`ModelInfoTrigger`) with the role the surface gives its models.
  Every word comes from the layer (`docs/ssot/models.yaml`); the labels from
  `modelInfo.*`. A model the layer does not know is left out, and with none
  left the block is not drawn.

  Registered in docs/ELEMENT_STRUCTURE_REGISTRY.md.
-->
<template>
  <section v-if="rows.length" class="smn">
    <h4 class="smn-head">{{ t('modelInfo.selectedModelsNote') }}</h4>
    <ul class="smn-list">
      <li v-for="r in rows" :key="r.key" class="smn-item">
        <div class="smn-name-row">
          <strong class="smn-name">{{ r.name }}</strong>
          <ModelInfoTrigger :model-key="r.modelKey" :role-id="roleId" />
        </div>
        <p v-if="r.meta" class="smn-meta">{{ r.meta }}</p>
        <p v-if="r.line" class="smn-line">{{ r.line }}</p>
      </li>
    </ul>
  </section>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import ModelInfoTrigger from '@/components/ModelInfoTrigger.vue'
import { useModelRegister } from '@/composables/useModelRegister'

const props = defineProps<{
  /** The models the surface is running, as the surface names them. */
  modelKeys: readonly string[]
  /** The role the surface gives these models (`place_roles` in the layer). */
  roleId?: string | null
}>()

const { t } = useI18n()
const register = useModelRegister()

const rows = computed(() => {
  const seen = new Set<string>()
  const out: { key: string; modelKey: string; name: string; meta: string; line: string }[] = []
  for (const k of props.modelKeys) {
    const p = register.profileFor(k, t)
    if (!p || seen.has(p.key)) continue
    seen.add(p.key)
    const meta = [
      p.family?.maker,
      p.year ? String(p.year) : '',
      p.openness ? t(`modelInfo.openness.${p.openness}`) : '',
    ].filter(Boolean).join(' · ')
    out.push({
      key: p.key,
      modelKey: k,
      name: p.name,
      meta,
      line: p.variantNote || p.family?.makerPurpose || '',
    })
  }
  return out
})
</script>

<style scoped>
/* Inside `.lab-note`: its type steps and its greys, one step quieter for the
   facts line. */
.smn { margin-top: 10px; }
.smn-head {
  margin: 0 0 6px;
  font-size: var(--flow-fs-hint);
  font-weight: 600;
  color: rgba(255, 255, 255, 0.88);
}
.smn-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.smn-name-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
}
.smn-name {
  font-size: var(--flow-fs-hint);
  color: rgba(255, 255, 255, 0.88);
}
.lab-note .smn-meta,
.lab-note .smn-line { margin: 2px 0 0; }
.lab-note .smn-meta { color: rgba(255, 255, 255, 0.55); }
</style>
