<template>
  <section class="canvas-section">
    <div class="canvas-header">
      <svg xmlns="http://www.w3.org/2000/svg" height="48" viewBox="0 0 24 24" width="48" fill="currentColor" class="canvas-header-icon">
        <path d="M22 11V3h-7v3H9V3H2v8h7V8h2v10h4v3h7v-8h-7v3h-2V8h2v3z"/>
      </svg>
      <div>
        <h2>{{ t('docs.guideCanvas.title') }}</h2>
        <p class="section-intro">{{ t('docs.guideCanvas.introBody') }}</p>
      </div>
    </div>

    <!-- The palette's own catalogue (data/canvasPalette.ts), so this list is what the palette shows. -->
    <div class="canvas-card nodes">
      <h3>{{ t('docs.guideCanvas.modulesTitle') }}</h3>
      <p>{{ t('docs.guideCanvas.modulesIntro') }}</p>
      <template v-for="cat in CANVAS_CATEGORIES" :key="cat.id">
        <h4>{{ t(cat.labelKey) }}</h4>
        <ul>
          <template v-for="type in cat.types" :key="type">
            <li v-if="getNodeDef(type)">
              <strong>{{ t(getNodeDef(type)!.labelKey) }}:</strong> {{ t(getNodeDef(type)!.descriptionKey) }}
            </li>
          </template>
        </ul>
      </template>
      <p>
        <strong>{{ t('canvas.nodeTypes.collector.label') }}:</strong> {{ t('docs.guideCanvas.collectorNote') }}
      </p>
    </div>

    <!-- The presets as the server serves them (lib/canvasPresets.ts). -->
    <div class="canvas-card paradigm">
      <h3>{{ t('docs.guideCanvas.presetsTitle') }}</h3>
      <p>{{ t('docs.guideCanvas.presetsBody') }}</p>
      <p v-if="presetError" class="pragmatic-note">{{ t('docs.guideCanvas.presetsUnavailable', { cause: presetError }) }}</p>
      <template v-for="kind in presetKinds" :key="kind.id">
        <h4>{{ t(`canvas.presets.kinds.${kind.id}`) }}</h4>
        <ul>
          <li v-for="info in kind.items" :key="info.id">
            <strong>{{ t(info.name) }}:</strong> {{ t(info.description) }}
          </li>
        </ul>
      </template>
    </div>

    <div class="canvas-card recursive">
      <h3>{{ t('docs.guideCanvas.evaluationTitle') }}</h3>
      <p>{{ t('docs.guideCanvas.evaluationBody') }}</p>
    </div>

    <div class="canvas-card interception">
      <h3>{{ t('docs.guideCanvas.batchTitle') }}</h3>
      <p>{{ t('docs.guideCanvas.batchBody') }}</p>
    </div>

    <div class="canvas-card">
      <h3>{{ t('docs.guideCanvas.filesTitle') }}</h3>
      <p>{{ t('docs.guideCanvas.filesBody') }}</p>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { CANVAS_CATEGORIES, getNodeDef } from '@/data/canvasPalette'
import { fetchCanvasPresets, type CanvasPresetInfo, type PresetKind } from '@/lib/canvasPresets'

const { t } = useI18n()

const presets = ref<CanvasPresetInfo[]>([])
const presetError = ref('')

const KIND_ORDER: PresetKind[] = ['basic', 'explore']
const presetKinds = computed(() =>
  KIND_ORDER.map(id => ({
    id,
    items: presets.value.filter(p => p.kind === id).sort((a, b) => a.order - b.order),
  })).filter(k => k.items.length > 0),
)

onMounted(async () => {
  try {
    presets.value = (await fetchCanvasPresets()).map(p => p.info)
  } catch (e) {
    presetError.value = e instanceof Error ? e.message : String(e)
  }
})
</script>
