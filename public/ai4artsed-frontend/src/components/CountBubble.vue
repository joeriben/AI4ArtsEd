<!--
  CountBubble (2026-11-22): the small red disc with a number in the upper
  right corner of a button of the header, for what waits for the one who
  sees it. First use: the date requests on the gear, for the admin only
  (App.vue, stores/dateRequests.ts). The host button is its containing block
  (position: relative) and says the number in its title as well; the disc is
  hidden from screen readers. From 100 on it reads "99+".
  docs/ELEMENT_STRUCTURE_REGISTRY.md.
-->
<script setup lang="ts">
defineProps<{ n: number }>()
</script>

<template>
  <span class="count-bubble" aria-hidden="true">{{ n > 99 ? '99+' : n }}</span>
</template>

<style scoped>
.count-bubble {
  position: absolute;
  top: 2px;
  right: 1px;
  min-width: 16px;
  height: 16px;
  padding: 0 4px;
  box-sizing: border-box;
  border-radius: 8px;
  background: #e53935;
  color: #fff;
  font-size: 10px;
  font-weight: 700;
  line-height: 16px;
  text-align: center;
  pointer-events: none;
}
</style>
