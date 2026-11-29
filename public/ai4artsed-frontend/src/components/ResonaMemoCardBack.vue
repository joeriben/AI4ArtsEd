<script lang="ts">
/** Where the text of a memo came from: lifted out of a reply of Together
 *  (`resona`; a plan stands in a reply too), brought onto the surface from the
 *  favourites or a held prompt (`brought`), or written on the note itself
 *  (`mine`). The memo's own field (resona.vue `MemoCard.source`). */
export type MemoSource = 'resona' | 'brought' | 'mine'
</script>

<!--
  The back of a memo on the Together board: where its text came from and when
  it was laid on the surface.

  The memo lay in a screen-space layer of its own until 2026-11-24 and had no
  back. It is a FlowCard now, like every other node of that board, and the
  turning is the card's; what is here is the content, in the drawing of the
  composition card's back (ResonaCompositionCardBack).
-->
<template>
  <div class="mb">
    <div class="mb-label">{{ t('resonaMemoCard.originLabel') }}</div>
    <p class="mb-origin">{{ originText }}</p>
    <div class="mb-meta">
      <span>{{ t('resonaMemoCard.timeLabel') }}: {{ timeText }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

const props = defineProps<{
  source: MemoSource
  /** When the memo was laid on the surface (ms). */
  createdAt: number
}>()

const { t } = useI18n()

const originText = computed(() => {
  if (props.source === 'brought') return t('resonaMemoCard.originBrought')
  if (props.source === 'mine') return t('resonaMemoCard.originMine')
  return t('resonaMemoCard.originReply')
})

const timeText = computed(() =>
  new Date(props.createdAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
)
</script>

<style scoped>
.mb {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
  padding: 0.7rem 0.9rem;
  color: rgba(230, 230, 230, 0.95);
}
.mb-label {
  font-size: 0.7rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: rgba(230, 230, 230, 0.5);
}
.mb-origin { margin: 0; font-size: 0.95rem; line-height: 1.55; }
.mb-meta {
  margin-top: 0.6rem;
  font-size: 0.75rem;
  color: rgba(230, 230, 230, 0.5);
}
</style>
