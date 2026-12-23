<!--
  LlmConnectionStatus — the platform's single live indicator for active model
  connections, multi-step tool rounds, elapsed seconds, and connection drops.

  Mounted once in FooterGallery.vue (and as the matching bottom-right anchor on
  `/` in App.vue where FooterGallery is hidden), consolidating the former
  Latent-Lab-only `.bar-place` readout so every surface of the platform carries
  the same non-redundant feedback without touching `.app-header` / `PolicyChips`.

  While a chat turn has steps, the pointer resting on the chip (or the
  keyboard focus) opens the platform's `InfoCard`: the model the chip's `title`
  names, then the steps of that turn (`TurnStepList`), flush with the chip's
  end edge. The chip then carries no `title`, which would stand over the card.
-->
<template>
  <button
    v-if="conn.status === 'active'"
    ref="chipEl"
    type="button"
    class="llm-conn-status"
    :class="{ active: !!conn.phase, 'local-place': !conn.phase, clickable: !!profileKey }"
    :style="heldWidth ? { minWidth: `${heldWidth}px` } : undefined"
    :title="promptSteps.length ? undefined : activeTitle"
    @click.stop="openProfile"
    @pointerenter="enterCard(true, $event)"
    @pointerleave="leaveCard"
    @focus="enterCard(true, $event)"
    @blur="leaveCard"
    @keydown.esc="closeCard"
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
  <InfoCard
    :open="cardOpen"
    :x="cardEnd"
    :y="cardY"
    :above="cardAbove"
    align="end"
    :rtl="cardRtl"
    :width="460"
    interactive
    @enter="keepCard"
    @leave="dismissCard"
  >
    <div v-if="modelHint" class="llm-conn-card-head">{{ activeTitle }}</div>
    <TurnStepList class="llm-conn-steps" :rows="promptSteps" />
  </InfoCard>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import InfoCard from '@/components/InfoCard.vue'
import TurnStepList from '@/components/TurnStepList.vue'
import { useInfoCard } from '@/composables/useInfoCard'
import { usePromptPhaseText } from '@/composables/usePromptPhaseText'
import { useLlmConnection } from '@/composables/useRunPlace'
import { llmPlace, localPlace, splitModelEffort, type ModelPlace } from '@/lib/modelPlace'
import { configuredModel, placeRoleId, registerLoaded } from '@/composables/useModelRegister'
import { openModelSteckbrief } from '@/composables/useModelSteckbrief'

registerLoaded()

const { t } = useI18n()
const route = useRoute()
const { connection: conn, dismissInterruption } = useLlmConnection()
// The steps of the turn this chip shows (no owner: the same stream as `conn`).
const { promptSteps } = usePromptPhaseText()
const {
  shown: cardShown,
  y: cardY,
  above: cardAbove,
  end: cardEnd,
  rtl: cardRtl,
  enter: enterCard,
  leave: leaveCard,
  keep: keepCard,
  dismiss: dismissCard,
  close: closeCard,
} = useInfoCard<true>()
// The card is armed whenever the pointer rests on the chip, and stands once
// the turn has steps: a pointer that came to rest while the connection was
// made gets the card with the first step.
const cardOpen = computed<boolean>(
  () => cardShown.value !== null && conn.value.status === 'active' && promptSteps.value.length > 0,
)
// The chip goes when the run ends, and no pointer leaves it then. Left armed,
// the card would come up over the next run with nobody resting on the chip.
watch(
  () => conn.value.status === 'active',
  (active) => { if (!active) closeCard() },
)
// While the card stands the chip keeps its width: its label gets shorter when
// the answer is written, and a pointer near its start edge would fall off it.
const chipEl = ref<HTMLElement | null>(null)
const heldWidth = ref<number | null>(null)
watch(cardOpen, (open) => {
  heldWidth.value = open && chipEl.value ? chipEl.value.offsetWidth : null
})

const activeRoleKey = computed<'together' | 'contesting' | 'help'>(() => {
  const path = route?.path ?? (typeof window !== 'undefined' ? window.location.pathname : '/')
  if (path.startsWith('/together')) return 'together'
  if (path.startsWith('/challenge') || path.startsWith('/contesting')) return 'contesting'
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

const modelHint = computed<string>(() => {
  const mp = resolvedPlace.value
  return mp
    ? (!mp.place || mp.id.startsWith(`${mp.place}/`) ? mp.id : `${mp.id} · ${mp.place}`)
    : profileKey.value
})

const activeTitle = computed<string>(() => {
  if (modelHint.value && profileKey.value) {
    return `${modelHint.value} · ${t('llmStatus.profileTooltip')}`
  }
  return modelHint.value || activeLabel.value
})

function openProfile() {
  if (!profileKey.value) return
  closeCard()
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

.llm-conn-card-head {
  margin-bottom: 0.4rem;
  font-family: var(--font-sans);
  font-size: 0.74rem;
  line-height: 1.35;
  color: rgba(255, 255, 255, 0.6);
  overflow-wrap: anywhere;
}

.llm-conn-steps {
  font-family: var(--font-sans);
  font-size: 0.8rem;
  line-height: 1.4;
}

@media (prefers-reduced-motion: reduce) {
  .llm-conn-ring::after {
    animation: none;
    border-color: #90caf9;
  }
}
</style>
