<!--
  LlmConnectionStatus — the platform's single live indicator for active model
  connections, multi-step tool rounds, elapsed seconds, and connection drops.

  Mounted once in FooterGallery.vue (and as the matching bottom-right anchor on
  `/` in App.vue where FooterGallery is hidden), consolidating the former
  Latent-Lab-only `.bar-place` readout so every surface of the platform carries
  the same non-redundant feedback without touching `.app-header` / `PolicyChips`.
-->
<template>
  <button
    v-if="conn.status === 'active'"
    type="button"
    class="llm-conn-status"
    :class="{ active: !!conn.phase, 'local-place': !conn.phase, clickable: !!profileKey }"
    :title="activeTitle"
    @click.stop="openProfile"
  >
    <span class="wait-ring llm-conn-ring" aria-hidden="true"></span>
    <span class="llm-conn-label">{{ activeLabel }}</span>
    <span class="llm-conn-sep" aria-hidden="true"> · </span>
    <span class="llm-conn-time">{{ formattedElapsed }}</span>
  </button>
  <button
    v-else-if="conn.status === 'interrupted'"
    type="button"
    class="llm-conn-status interrupted"
    :title="t('llmStatus.dismissTooltip')"
    @click.stop="dismissInterruption"
  >
    <span class="llm-conn-dot-err" aria-hidden="true"></span>
    <span class="llm-conn-label">{{ t('llmStatus.interrupted') }}</span>
  </button>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import { useLlmConnection } from '@/composables/useRunPlace'
import { llmPlace, localPlace, splitModelEffort, type ModelPlace } from '@/lib/modelPlace'
import { configuredModel, placeRoleId, registerLoaded } from '@/composables/useModelRegister'
import { openModelSteckbrief } from '@/composables/useModelSteckbrief'

registerLoaded()

const { t } = useI18n()
const route = useRoute()
const { connection: conn, dismissInterruption } = useLlmConnection()

const activeRoleKey = computed<'together' | 'contesting' | 'help'>(() => {
  const path = route?.path ?? (typeof window !== 'undefined' ? window.location.pathname : '/')
  if (path.startsWith('/together')) return 'together'
  if (path.startsWith('/contesting')) return 'contesting'
  return 'help'
})

const resolvedPlace = computed<ModelPlace | null>(() => {
  const m = conn.value.model
  if (!m) return null
  return m.local ? localPlace(m.model, t) : llmPlace(m.model, t)
})

const profileKey = computed<string>(() => {
  if (conn.value.model?.model) {
    return splitModelEffort(conn.value.model.model).base
  }
  if (conn.value.phase && conn.value.phase !== 'checking_image') {
    const cfg = configuredModel(activeRoleKey.value)
    return cfg ? splitModelEffort(cfg).base : ''
  }
  return ''
})

const activeLabel = computed<string>(() => {
  const c = conn.value
  const mp = resolvedPlace.value
  // Non-chat model runs (Latent Lab / Diffusion / Audio / Text probes) show model · place.
  if (!c.phase && mp) {
    return mp.place ? `${mp.name} · ${mp.place}` : mp.name
  }
  if (c.phase === 'checking_image') {
    return t('llmStatus.checkingImage')
  }
  if (c.phase === 'writing') {
    return t('llmStatus.answering')
  }
  if (c.step > 0) {
    return t('llmStatus.activeStep', { step: c.step })
  }
  return t('llmStatus.active')
})

const formattedElapsed = computed<string>(() => {
  const total = Math.max(0, conn.value.elapsedSeconds)
  const mins = Math.floor(total / 60)
  const secs = total % 60
  return `${mins}:${String(secs).padStart(2, '0')}`
})

const activeTitle = computed<string>(() => {
  const mp = resolvedPlace.value
  const modelHint = mp
    ? (!mp.place || mp.id.startsWith(`${mp.place}/`) ? mp.id : `${mp.id} · ${mp.place}`)
    : profileKey.value
  if (modelHint && profileKey.value) {
    return `${modelHint} · ${t('llmStatus.profileTooltip')}`
  }
  return modelHint || activeLabel.value
})

function openProfile() {
  if (!profileKey.value) return
  const roleId = conn.value.phase ? placeRoleId(activeRoleKey.value) : null
  openModelSteckbrief({ modelKey: profileKey.value, roleId })
}
</script>

<style scoped>
.llm-conn-status {
  display: inline-flex;
  align-items: center;
  gap: 0.42rem;
  max-width: 100%;
  min-width: 0;
  height: 24px;
  padding: 0 0.62rem;
  border-radius: 5px;
  background: rgba(100, 181, 246, 0.12);
  border: 1px solid rgba(100, 181, 246, 0.36);
  color: #dbeafe;
  font-family: var(--font-sans);
  font-size: var(--flow-fs-sub);
  font-weight: 400;
  line-height: 1;
  white-space: nowrap;
  cursor: default;
  transition: border-color 0.15s ease, background-color 0.15s ease;
}

.llm-conn-status.clickable {
  cursor: pointer;
}

.llm-conn-status.clickable:hover {
  background: rgba(100, 181, 246, 0.2);
  border-color: rgba(144, 202, 249, 0.58);
}

.llm-conn-status.interrupted {
  background: rgba(229, 115, 115, 0.16);
  border-color: rgba(239, 154, 154, 0.52);
  color: #ffcdd2;
  cursor: pointer;
}

.llm-conn-status.interrupted:hover {
  background: rgba(229, 115, 115, 0.24);
}

.llm-conn-ring {
  display: inline-flex;
  align-items: center;
  flex: 0 0 auto;
  color: #90caf9;
}
.llm-conn-ring::after {
  margin-inline-start: 0;
}

.llm-conn-dot-err {
  width: 8px;
  height: 8px;
  flex: 0 0 8px;
  border-radius: 50%;
  background: #ef5350;
}

.llm-conn-label {
  overflow: hidden;
  text-overflow: ellipsis;
  min-width: 0;
}

.llm-conn-sep {
  flex: 0 0 auto;
  color: rgba(255, 255, 255, 0.42);
}

.llm-conn-time {
  flex: 0 0 auto;
  font-family: 'SF Mono', 'Fira Code', ui-monospace, monospace;
  font-variant-numeric: tabular-nums;
  color: #90caf9;
}

@media (prefers-reduced-motion: reduce) {
  .llm-conn-ring::after {
    animation: none;
    border-color: #90caf9;
  }
}
</style>
