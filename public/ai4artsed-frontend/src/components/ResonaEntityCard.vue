<!--
  The front of an anchor: what a room worked out, standing on the centre table
  or kept as a rotatable entity in the own shelf (2026-12-03).

  Shows the kind (or optional bar-lead outside), optional author/year citation,
  title (.ec-name), and an optional excerpt preview; the full excerpt/scenario
  and source reference stand on the back (ResonaEntityCardBack) via FlowCard's
  450 ms hold-to-turn.
-->
<template>
  <div class="ec" :class="{ compact, 'no-kind': hideKind }">
    <div v-if="!hideKind" class="ec-kind">{{ kindLabel }}</div>
    <div v-if="cite" class="ec-cite">{{ cite }}</div>
    <div class="ec-name">{{ name }}</div>
    <p v-if="excerpt" class="ec-excerpt">{{ excerpt }}</p>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

const props = withDefaults(defineProps<{
  kind: string
  name: string
  cite?: string
  excerpt?: string
  compact?: boolean
  hideKind?: boolean
}>(), {
  cite: '',
  excerpt: '',
  compact: false,
  hideKind: false,
})

const { t } = useI18n()

const KINDS = ['apparatus', 'note', 'document', 'page', 'scenario']

const kindLabel = computed(() =>
  KINDS.includes(props.kind) ? t(`resonaEntityCard.${props.kind}`) : props.kind
)
</script>

<style scoped>
.ec {
  display: flex;
  flex-direction: column;
  gap: 0.32rem;
  padding: 0.65rem 0.8rem 0.75rem;
  height: 100%;
  box-sizing: border-box;
  color: rgba(236, 234, 246, 0.96);
}
.ec.compact {
  padding: 0.55rem 0.68rem 0.65rem;
  gap: 0.24rem;
}
.ec-kind {
  font-size: 0.62rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: rgba(230, 230, 230, 0.48);
}
.ec-cite {
  font-size: 0.7rem;
  line-height: 1.3;
  color: #a59ec6;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.ec-name {
  font-size: 0.86rem;
  font-weight: 600;
  line-height: 1.34;
  color: #f4f2fc;
  overflow: hidden;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 3;
  line-clamp: 3;
}
.ec.compact .ec-name {
  font-size: 0.79rem;
  -webkit-line-clamp: 2;
  line-clamp: 2;
}
.ec-excerpt {
  margin: 0.1rem 0 0;
  font-size: 0.77rem;
  line-height: 1.45;
  color: rgba(214, 210, 232, 0.84);
  overflow: hidden;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 4;
  line-clamp: 4;
}
.ec.compact .ec-excerpt {
  font-size: 0.72rem;
  line-height: 1.4;
  -webkit-line-clamp: 3;
  line-clamp: 3;
}
</style>
