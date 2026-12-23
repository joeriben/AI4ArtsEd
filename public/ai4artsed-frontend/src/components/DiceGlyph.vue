<!--
  DiceGlyph — THE sign of a perspective that is drawn anew on every run: one die
  showing five, tilted. One colour, stroke and pips, `currentColor`, so the host
  sets colour and size, as with `LoraGlyph`.
  It is the face of that perspective's disc on the Flow table (the sign slot of
  `PerspectiveBubble`, `light`, because the name lies over it) and stands beside
  the drawn name in a Canvas interception node.
  See docs/ELEMENT_STRUCTURE_REGISTRY.md.
-->
<script setup lang="ts">
withDefaults(defineProps<{ light?: boolean }>(), { light: false })
</script>
<template>
  <svg
    xmlns="http://www.w3.org/2000/svg"
    viewBox="0 0 64 64"
    aria-hidden="true"
    fill="none"
    stroke="currentColor"
    :stroke-width="light ? 1.9 : 4"
    stroke-linejoin="round"
  >
    <g transform="rotate(-12 32 32)">
      <rect x="13" y="13" width="38" height="38" rx="8" />
      <!-- Light, the pips are rings and paler: the name lies over them. -->
      <g
        :fill="light ? 'none' : 'currentColor'"
        :stroke="light ? 'currentColor' : 'none'"
        :stroke-width="light ? 1.42 : undefined"
        :opacity="light ? 0.5 : undefined"
      >
        <circle cx="22.5" cy="22.5" r="4" />
        <circle cx="41.5" cy="22.5" r="4" />
        <circle cx="32" cy="32" r="4" />
        <circle cx="22.5" cy="41.5" r="4" />
        <circle cx="41.5" cy="41.5" r="4" />
      </g>
    </g>
  </svg>
</template>

<style scoped>
svg {
  display: block;
  width: 100%;
  height: 100%;
}
</style>
