<template>
  <div dir="ltr" class="provenance-wrapper" v-if="hasProvenance || hasBasicMeta">
    <button class="provenance-toggle" @click="expanded = !expanded">
      <img :src="infoIcon" alt="" class="provenance-icon" />
      <span class="provenance-toggle-label">{{ t('provenance.title') }}</span>
      <span class="provenance-chevron" :class="{ 'chevron-open': expanded }">&#9662;</span>
    </button>

    <Transition name="provenance-expand">
      <div v-if="expanded" class="provenance-card">
        <!-- Easy: the short view -->
        <template v-if="uiMode === 'easy'">
          <div class="provenance-kids">
            <p v-if="modelName" class="kids-line">
              <span class="kids-label">{{ t('provenance.modelInline') }}</span> <ModelName :model-key="modelUsed" :label="modelName" />
            </p>
            <p v-if="publisher" class="kids-line">
              <span class="kids-label">{{ t('provenance.madeBy') }}</span> {{ publisher }}
            </p>
            <p v-if="trainingData" class="kids-line">
              <span class="kids-label">{{ t('provenance.learnedFrom') }}</span> {{ trainingData }}
            </p>
            <p v-if="meta?.params" class="kids-line">
              <span class="kids-label">{{ t('provenance.howBig') }}</span> {{ meta.params }}
            </p>
            <p class="kids-note">{{ t('provenance.kidsNote') }}</p>
            <button v-if="profileKey" type="button" class="provenance-profile" @click="openProfile">
              {{ t('modelInfo.openProfile') }}
            </button>
          </div>
        </template>

        <!-- Medium + Expert: full card -->
        <template v-else>
          <div class="model-specs">
            <div v-if="modelName" class="spec-row">
              <span class="spec-label">{{ t('provenance.model') }}</span>
              <ModelName class="spec-value" :model-key="modelUsed" :label="modelName" />
            </div>
            <div v-if="publisher" class="spec-row">
              <span class="spec-label">{{ t('provenance.publisher') }}</span>
              <span class="spec-value">{{ publisher }}</span>
            </div>
            <div v-if="architecture" class="spec-row">
              <span class="spec-label">{{ t('provenance.architecture') }}</span>
              <span class="spec-value">{{ architecture }}</span>
            </div>
            <div v-if="meta?.params" class="spec-row">
              <span class="spec-label">{{ t('provenance.parameters') }}</span>
              <span class="spec-value">{{ meta.params }}</span>
            </div>
            <div v-if="license" class="spec-row">
              <span class="spec-label">{{ t('provenance.license') }}</span>
              <span class="spec-value">{{ license }}</span>
            </div>
            <div v-if="trainingData" class="spec-row">
              <span class="spec-label">{{ t('provenance.trainingData') }}</span>
              <span class="spec-value">{{ trainingData }}</span>
            </div>
            <div v-if="meta?.safety_by_design" class="spec-row">
              <span class="spec-label">{{ t('provenance.safetyByDesign') }}</span>
              <span class="spec-value">{{ meta.safety_by_design }}</span>
            </div>
          </div>

          <!-- What the models layer records of the model's family
               (docs/ssot/models.yaml): what its maker built it for and what
               is documented of its output. -->
          <div v-if="profile?.family?.makerPurpose" class="spec-section">
            <span class="section-label">{{ t('modelInfo.makerPurpose') }}</span>
            <p class="spec-text">{{ profile.family.makerPurpose }}</p>
          </div>
          <div v-if="profile?.family?.documentedEffects" class="spec-section">
            <span class="section-label">{{ t('modelInfo.documentedEffects') }}</span>
            <p class="spec-text">{{ profile.family.documentedEffects }}</p>
          </div>

          <!-- Provenance details (if available) -->
          <template v-if="provenance">
            <div v-if="provenance.training_data_sources?.length" class="spec-section">
              <span class="section-label">{{ t('provenance.sources') }}</span>
              <ul class="provenance-list">
                <li v-for="(source, i) in provenance.training_data_sources" :key="i">{{ source }}</li>
              </ul>
            </div>

            <div v-if="provenance.training_data_consent" class="spec-row">
              <span class="spec-label">{{ t('provenance.consent') }}</span>
              <span class="spec-value consent-badge" :class="'consent-' + provenance.training_data_consent">
                {{ t('provenance.consentValues.' + provenance.training_data_consent) }}
              </span>
            </div>

            <div v-if="biases.length" class="spec-section">
              <span class="section-label">{{ t('provenance.knownBiases') }}</span>
              <ul class="provenance-list provenance-biases">
                <li v-for="(bias, i) in biases" :key="i">{{ bias }}</li>
              </ul>
            </div>

            <div v-if="gaps.length" class="spec-section">
              <span class="section-label">{{ t('provenance.knownGaps') }}</span>
              <ul class="provenance-list provenance-gaps">
                <li v-for="(gap, i) in gaps" :key="i">{{ gap }}</li>
              </ul>
            </div>
          </template>

          <!-- The reflection prompt, at medium -->
          <p v-if="uiMode === 'medium'" class="youth-reflection">
            {{ t('provenance.youthReflection') }}
          </p>

          <button v-if="profileKey" type="button" class="provenance-profile" @click="openProfile">
            {{ t('modelInfo.openProfile') }}
          </button>
        </template>
      </div>
    </Transition>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import infoIcon from '@/assets/icons/info_24dp_E3E3E3_FILL0_wght400_GRAD0_opsz24.svg'
import { useUiModeStore } from '@/stores/uiMode'
import { modelShort } from '@/lib/modelPlace'
import ModelName from '@/components/ModelName.vue'
import { profileFor, resolveVariantKey } from '@/composables/useModelRegister'
import { openModelSteckbrief } from '@/composables/useModelSteckbrief'

interface ProvenanceData {
  training_data_disclosed?: boolean
  training_data_sources?: string[]
  training_data_size?: string
  training_data_consent?: string
  geographic_origin?: string
  known_biases?: Array<{ en: string; [key: string]: string }>
  known_gaps?: Array<{ en: string; [key: string]: string }>
}

interface Props {
  meta: Record<string, any> | null
  /** The technical role the model took where the result stands
   *  (`profiles.roles`), shown first in the model's profile. */
  roleId?: string | null
}

const props = defineProps<Props>()
const { t, locale } = useI18n()
// How much of the card is shown: 'easy' | 'medium' | 'expert'. Nothing here
// is filtered, only shown at different depth, and that is what the UI mode
// decides: read from its store, since 2026-10-10. Until then the mode was a
// prop that every caller set to 'medium', so the card showed the youth
// depth in every mode (finding S-017 of the code review of 2026-10-10). (The translation keys kidsNote and
// youthReflection keep their own names, in ten locale files.)
const uiMode = computed(() => useUiModeStore().mode)
const expanded = ref(false)

const provenance = computed<ProvenanceData | null>(() => props.meta?.provenance ?? null)

// Which model the sheet is about: the one the run reports it generated with
// (`model_used`, devserver/my_app/services/model_meta.py), read the way
// lib/modelPlace.ts reads a model for the model-place bar (`modelShort`), the
// whole value on hover. A config's display_name names the config, which on
// the Latent Lab's instruments is the instrument; it does not name the model.
// A run that reported none shows no model row.
const modelUsed = computed<string>(() => props.meta?.model_used || '')
const modelName = computed<string>(() => (modelUsed.value ? modelShort(modelUsed.value) : ''))

// What the models layer records of that model (`useModelRegister.profileFor`,
// docs/ssot/models.yaml). The config's own meta comes first where it states a
// fact; the layer fills what it leaves out. While the register has not come,
// the card is the config's alone.
const profileKey = computed<string>(() => (resolveVariantKey(modelUsed.value) ? modelUsed.value : ''))
const profile = computed(() => (profileKey.value ? profileFor(profileKey.value, t) : null))
const publisher = computed<string>(() => props.meta?.publisher || profile.value?.family?.maker || '')
const architecture = computed<string>(
  () => props.meta?.architecture || profile.value?.family?.architecture || '',
)
const license = computed<string>(() => props.meta?.license || profile.value?.family?.license || '')
const trainingData = computed<string>(
  () => props.meta?.fair_culture || profile.value?.family?.sourcesShort || '',
)

function openProfile() {
  if (!profileKey.value) return
  openModelSteckbrief({ modelKey: profileKey.value, roleId: props.roleId ?? null })
}

const hasProvenance = computed(() => !!provenance.value)
const hasBasicMeta = computed(
  () => !!modelName.value || !!publisher.value || !!trainingData.value,
)

const biases = computed(() => {
  if (!provenance.value?.known_biases) return []
  return provenance.value.known_biases.map(b => b[locale.value] || b.en)
})

const gaps = computed(() => {
  if (!provenance.value?.known_gaps) return []
  return provenance.value.known_gaps.map(g => g[locale.value] || g.en)
})
</script>

<style scoped>
.provenance-wrapper {
  margin-top: 0.75rem;
}

.provenance-toggle {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  background: none;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 8px;
  padding: 0.4rem 0.75rem;
  cursor: pointer;
  color: rgba(255, 255, 255, 0.6);
  font-size: 0.78rem;
  transition: all 0.2s ease;
  width: 100%;
  text-align: left;
}

.provenance-toggle:hover {
  border-color: rgba(255, 255, 255, 0.2);
  color: rgba(255, 255, 255, 0.8);
}

.provenance-icon {
  width: 16px;
  height: 16px;
  opacity: 0.6;
}

.provenance-toggle-label {
  flex: 1;
}

.provenance-chevron {
  font-size: 0.7rem;
  transition: transform 0.2s ease;
}

.chevron-open {
  transform: rotate(180deg);
}

.provenance-card {
  background: rgb(var(--surface-1-rgb) / 0.8);
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 12px;
  padding: 1rem;
  margin-top: 0.5rem;
}

/* Spec grid — reuses DenoisingProgressView pattern */
.model-specs {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: 0.35rem 0.75rem;
}

.spec-row {
  display: contents;
}

.spec-label {
  font-size: 0.78rem;
  color: rgba(255, 255, 255, 0.5);
  white-space: nowrap;
}

.spec-value {
  font-size: 0.78rem;
  color: rgba(255, 255, 255, 0.85);
  font-family: 'SF Mono', 'Fira Code', monospace;
}

/* Provenance sections */
.spec-section {
  margin-top: 0.75rem;
  padding-top: 0.75rem;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
}

.section-label {
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  color: rgba(255, 255, 255, 0.4);
  display: block;
  margin-bottom: 0.4rem;
}

.provenance-list {
  list-style: none;
  padding: 0;
  margin: 0;
}

.provenance-list li {
  font-size: 0.78rem;
  color: rgba(255, 255, 255, 0.75);
  padding: 0.2rem 0 0.2rem 0.75rem;
  position: relative;
}

.provenance-list li::before {
  content: '';
  position: absolute;
  left: 0;
  top: 0.55rem;
  width: 4px;
  height: 4px;
  border-radius: 50%;
}

.provenance-biases li::before {
  background: rgba(255, 183, 77, 0.6);
}

.provenance-gaps li::before {
  background: rgba(239, 83, 80, 0.5);
}

/* Consent badges */
.consent-badge {
  padding: 0.1rem 0.4rem;
  border-radius: 4px;
  font-size: 0.72rem;
}

.consent-none, .consent-unknown {
  background: rgba(239, 83, 80, 0.15);
  color: rgba(239, 83, 80, 0.9);
}

.consent-partial {
  background: rgba(255, 183, 77, 0.15);
  color: rgba(255, 183, 77, 0.9);
}

.consent-full {
  background: rgba(76, 175, 80, 0.15);
  color: rgba(76, 175, 80, 0.9);
}

/* Kids mode */
.provenance-kids {
  padding: 0.25rem 0;
}

.kids-line {
  font-size: 0.85rem;
  color: rgba(255, 255, 255, 0.8);
  margin: 0.3rem 0;
}

.kids-label {
  color: rgba(255, 255, 255, 0.5);
}

.kids-note {
  font-size: 0.8rem;
  color: rgba(255, 183, 77, 0.7);
  margin-top: 0.75rem;
  font-style: italic;
}

/* Youth reflection */
.youth-reflection {
  font-size: 0.8rem;
  color: rgba(76, 175, 80, 0.7);
  margin-top: 0.75rem;
  padding-top: 0.5rem;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
  font-style: italic;
}

/* The family's texts from the models layer */
.spec-text {
  margin: 0;
  font-size: 0.8rem;
  line-height: 1.5;
  color: rgba(255, 255, 255, 0.75);
}

/* The button to the model's profile (components/ModelSteckbrief.vue) */
.provenance-profile {
  display: block;
  margin-top: 0.75rem;
  padding: 0.3rem 0.7rem;
  border: 1px solid var(--surface-4);
  border-radius: 6px;
  background: var(--surface-2);
  color: rgba(255, 255, 255, 0.8);
  font-size: 0.78rem;
  cursor: pointer;
}

.provenance-profile:hover {
  background: var(--surface-3);
}

/* Expand transition */
.provenance-expand-enter-active,
.provenance-expand-leave-active {
  transition: all 0.25s ease;
  overflow: hidden;
}

.provenance-expand-enter-from,
.provenance-expand-leave-to {
  opacity: 0;
  max-height: 0;
  margin-top: 0;
  padding: 0;
}

.provenance-expand-enter-to,
.provenance-expand-leave-from {
  opacity: 1;
  max-height: 600px;
}

/* Mobile */
@media (max-width: 600px) {
  .model-specs {
    grid-template-columns: 1fr;
  }

  .spec-row {
    display: flex;
    flex-direction: column;
    gap: 0.1rem;
  }
}
</style>
