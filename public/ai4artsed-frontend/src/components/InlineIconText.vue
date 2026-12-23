<template>
  <span class="inline-icon-run">
    <template v-for="(seg, idx) in segments" :key="idx">
      <template v-if="seg.kind === 'text'">{{ seg.value }}</template>
      <code v-else-if="seg.kind === 'code'" class="ii-code">{{ seg.value }}</code>
      <strong v-else-if="seg.kind === 'bold'">
        <InlineIconText :text="''" :segments-override="seg.children" />
      </strong>
      <em v-else-if="seg.kind === 'italic'">
        <InlineIconText :text="''" :segments-override="seg.children" />
      </em>
      <svg
        v-else-if="seg.kind === 'icon'"
        class="ii-glyph"
        :class="[seg.spec.tone ? `ii-${seg.spec.tone}` : '', { 'ii-flag-wide': seg.spec.tone === 'flag' }]"
        :viewBox="seg.spec.viewBox"
        :fill="seg.spec.stroke ? 'none' : 'currentColor'"
        :stroke="seg.spec.stroke ? 'currentColor' : undefined"
        :stroke-width="seg.spec.stroke ? (seg.spec.strokeWidth ?? 1.8) : undefined"
        :stroke-linecap="seg.spec.stroke ? 'round' : undefined"
        :stroke-linejoin="seg.spec.stroke ? 'round' : undefined"
        aria-hidden="true"
      >
        <template v-for="(node, ni) in seg.spec.nodes" :key="ni">
          <path
            v-if="node.tag === 'path'"
            :d="node.d"
            :fill="node.fill"
            :stroke="node.stroke"
            :stroke-width="node.strokeWidth"
            :stroke-linecap="node.strokeLinecap"
            :opacity="node.opacity"
          />
          <circle
            v-else-if="node.tag === 'circle'"
            :cx="node.cx"
            :cy="node.cy"
            :r="node.r"
            :fill="node.fill"
            :fill-opacity="node.fillOpacity"
            :stroke="node.stroke"
            :stroke-opacity="node.strokeOpacity"
            :stroke-width="node.strokeWidth"
          />
          <rect
            v-else-if="node.tag === 'rect'"
            :x="node.x"
            :y="node.y"
            :width="node.width"
            :height="node.height"
            :rx="node.rx"
            :fill="node.fill"
          />
          <polygon
            v-else-if="node.tag === 'polygon'"
            :points="node.points"
          />
        </template>
      </svg>
    </template>
  </span>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { parseInlineSegments, type InlineSegment } from '@/lib/inlineIcons'

defineOptions({ name: 'InlineIconText' })

const props = defineProps<{
  text: string
  segmentsOverride?: InlineSegment[]
}>()

const segments = computed(() => props.segmentsOverride ?? parseInlineSegments(props.text))
</script>

<style scoped>
.inline-icon-run {
  display: inline;
}

.ii-code {
  font-family: 'JetBrains Mono', 'Fira Code', monospace;
  font-size: 0.88em;
  padding: 0.05em 0.3em;
  border-radius: 3px;
  background: var(--surface-2);
}

.ii-glyph {
  display: inline-block;
  width: 1.08em;
  height: 1.08em;
  vertical-align: -0.17em;
  margin-inline: 0.1em;
  flex-shrink: 0;
  opacity: 0.92;
}

.ii-glyph.ii-flag-wide {
  width: 1.55em;
  height: 0.78em;
  vertical-align: -0.06em;
  border-radius: 1.5px;
}

.ii-glyph.ii-green {
  color: #4caf50;
}

.ii-glyph.ii-yellow {
  color: #ffb300;
}

.ii-glyph.ii-purple {
  color: #b388ff;
}

.ii-glyph.ii-blueprint {
  color: var(--figure-tint, #5c8cb0);
}
</style>
