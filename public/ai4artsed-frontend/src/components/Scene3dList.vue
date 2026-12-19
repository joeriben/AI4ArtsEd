<!--
  Scene3dList - what is in the scene of the 3D window, by name
  (components/Scene3dEditor.vue, 2026-12-16): the objects, and under each the
  parts it consists of. A press selects, with Shift (or while several are being
  selected) it comes to what is selected. The eye hides an object or a part: a
  wall that stands before everything else.
-->
<template>
  <ul class="s3l">
    <template v-for="thing in things" :key="thing.id">
      <li v-for="row in [thing, ...thing.parts]" :key="row.id" :class="{ part: row !== thing, on: selected.includes(row.id), off: row.hidden || thing.hidden }">
        <button type="button" class="s3l-name" :aria-pressed="selected.includes(row.id)" @click="emit('pick', row.id, $event.shiftKey)">{{ row.title }}</button>
        <button
          type="button"
          class="s3l-eye"
          :title="t(row.hidden ? 'x2xFlow.scene3d.show' : 'x2xFlow.scene3d.hide')"
          :aria-label="t(row.hidden ? 'x2xFlow.scene3d.show' : 'x2xFlow.scene3d.hide')"
          @click="emit('hide', row.id, !row.hidden)"
        ><svg viewBox="0 -960 960 960" aria-hidden="true"><path :d="row.hidden ? DRAWING.unseen : DRAWING.seen" /></svg></button>
      </li>
    </template>
  </ul>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import type { Listed } from '@/composables/useScene3dStage'
import { DRAWING } from '@/lib/scene3dDrawings'

defineProps<{ things: Listed[]; selected: string[] }>()
const emit = defineEmits<{ pick: [id: string, more: boolean]; hide: [id: string, on: boolean] }>()
const { t } = useI18n()
</script>

<style scoped>
.s3l { list-style: none; margin: 0; padding: 0; }
.s3l li { display: flex; align-items: center; border-radius: 6px; }
.s3l li.part { margin-inline-start: 16px; }
.s3l li.on { background: rgba(255, 179, 0, 0.16); }
.s3l button { font: inherit; color: inherit; background: none; border: 0; padding: 0; cursor: pointer; }
.s3l-name {
  flex: 1; min-width: 0; min-height: 36px; padding: 4px 8px !important; text-align: start;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: rgba(255, 255, 255, 0.85) !important;
}
.s3l li.part .s3l-name { color: rgba(255, 255, 255, 0.65) !important; }
.s3l li.on .s3l-name { color: #ffb300 !important; }
.s3l li.off .s3l-name { opacity: 0.45; }
.s3l li:not(.on):hover { background: rgba(255, 255, 255, 0.06); }
.s3l-eye { flex: none; width: 36px; height: 36px; display: grid; place-items: center; color: rgba(255, 255, 255, 0.5) !important; }
.s3l-eye:hover { color: #fff !important; }
.s3l-eye svg { width: 18px; height: 18px; fill: currentColor; display: block; }
</style>
