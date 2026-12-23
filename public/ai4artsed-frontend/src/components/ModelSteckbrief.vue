<!--
  ModelSteckbrief — THE profile of one model, app-wide.

  One dialog for the platform, mounted once in `App.vue`, opened from wherever
  a model is named (`composables/useModelSteckbrief.ts`): the button at the
  foot of a model's card (`InfoCardFacts`), which every model's name opens
  (`ModelNameLayer`), the provenance card under a result
  (`ModelProvenanceCard`). It stands in the platform's frame for a layer
  (`OverlayFrame`, size `reading`): Escape, a click on the ground and the ×
  close it.

  Two parts. Where the caller names the technical role the model takes at its
  place, that role comes first: what happens there and along which axes the
  models that can take it differ (`profiles.roles`). Then the model: the
  variant with its family's maker, country, year, openness, size, memory,
  licence, consent and corpus disclosure as one row of marks, and the family's
  texts. Every word of it is the models layer's (docs/ssot/models.yaml, served
  under `profiles` by GET /api/models/register); the labels are
  `modelInfo.*`. A model the layer does not hold opens nothing.
-->
<template>
  <OverlayFrame :model-value="open" :title="t('modelInfo.profileTitle')" @update:model-value="onFrame">
    <div v-if="profile || role" class="steckbrief-body">
      <section v-if="role" class="sb-section">
        <h2 class="sb-rubric">{{ t('modelInfo.roleHeading') }}</h2>
        <h3 class="sb-name">{{ role.label }}</h3>
        <dl class="sb-facts">
          <div v-if="role.whatHappens" class="sb-fact">
            <dt>{{ t('modelInfo.roleProcess') }}</dt>
            <dd>{{ role.whatHappens }}</dd>
          </div>
          <div v-if="role.whatDiffers" class="sb-fact">
            <dt>{{ t('modelInfo.roleDifferences') }}</dt>
            <dd>{{ role.whatDiffers }}</dd>
          </div>
        </dl>
      </section>

      <section v-if="profile" class="sb-section">
        <h2 class="sb-rubric">{{ t('modelInfo.familyHeading') }}</h2>
        <h3 class="sb-name">{{ profile.name }}</h3>
        <!-- The family's title only where it says more than the variant's name. -->
        <div v-if="profile.family?.title && profile.family.title !== profile.name" class="sb-family">{{ profile.family.title }}</div>

        <ul class="sb-badges">
          <li v-for="b in badges" :key="b.key" class="sb-badge" :class="b.tone ? `tone-${b.tone}` : ''">
            {{ b.text }}
          </li>
        </ul>

        <p v-if="profile.variantNote" class="sb-note">{{ profile.variantNote }}</p>

        <dl class="sb-facts">
          <div v-if="profile.family?.makerPurpose" class="sb-fact">
            <dt>{{ t('modelInfo.makerPurpose') }}</dt>
            <dd>{{ profile.family.makerPurpose }}</dd>
          </div>
          <div v-if="profile.family?.documentedEffects" class="sb-fact">
            <dt>{{ t('modelInfo.documentedEffects') }}</dt>
            <dd>{{ profile.family.documentedEffects }}</dd>
          </div>
          <div v-if="profile.family?.architecture" class="sb-fact">
            <dt>{{ t('modelInfo.architecture') }}</dt>
            <dd>{{ profile.family.architecture }}</dd>
          </div>
          <div v-if="profile.family?.sourcesShort" class="sb-fact">
            <dt>{{ t('modelInfo.trainingAndLicense') }}</dt>
            <dd>{{ profile.family.sourcesShort }}</dd>
          </div>
          <div v-if="links.length" class="sb-fact sb-fact-wide">
            <dt>{{ t('modelInfo.primarySource') }}</dt>
            <dd>
              <ul class="sb-links">
                <li v-for="l in links" :key="l.url">
                  <a :href="l.url" target="_blank" rel="noopener noreferrer">{{ l.label }}</a>
                </li>
              </ul>
            </dd>
          </div>
        </dl>
      </section>
    </div>
  </OverlayFrame>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import OverlayFrame from '@/components/OverlayFrame.vue'
import { countryName, profileFor, roleFor, useModelRegister } from '@/composables/useModelRegister'
import { closeModelSteckbrief, useModelSteckbrief } from '@/composables/useModelSteckbrief'

const { t, locale } = useI18n()
// Asks for the register where nothing else on the page has yet.
useModelRegister()
const { current } = useModelSteckbrief()

const profile = computed(() => {
  if (!current.value) return null
  const p = profileFor(current.value.modelKey, t, current.value.activeCodingModel)
  if (!p || !current.value.anySize) return p
  // What belongs to one size of the generation stays out.
  return { ...p, params_b: null, params_b_estimate: null, vram_gb: null, variantNote: undefined, source: undefined }
})
const role = computed(() => (current.value ? roleFor(current.value.roleId, t) : null))

/** Open while a request stands that names something the layer holds. */
const open = computed(() => !!current.value && (!!profile.value || !!role.value))

function onFrame(value: boolean) {
  if (!value) closeModelSteckbrief()
}

function num(n: number): string {
  return new Intl.NumberFormat(locale.value, { maximumFractionDigits: 1 }).format(n)
}

interface Badge {
  key: string
  text: string
  tone?: 'full' | 'partial' | 'none'
}

const CONSENT_KEY = {
  explicit: 'consentExplicit',
  partial: 'consentPartial',
  none: 'consentNone',
  unknown: 'consentUnknown',
} as const

const OPENNESS_TONE = { open: 'full', weights: 'partial', closed: 'none' } as const

/** The row of marks: who, where, when, how open, how big, what it was
 *  trained on. A fact the layer does not record is left out. */
const badges = computed<Badge[]>(() => {
  const p = profile.value
  if (!p) return []
  const f = p.family
  const out: Badge[] = []
  if (f?.maker) out.push({ key: 'maker', text: f.maker })
  if (f?.country) out.push({ key: 'country', text: countryName(f.country, locale.value) })
  if (p.year) out.push({ key: 'year', text: String(p.year) })
  if (p.openness) {
    out.push({ key: 'openness', text: t(`modelInfo.openness.${p.openness}`), tone: OPENNESS_TONE[p.openness] })
  }
  if (p.params_b) out.push({ key: 'params', text: t('modelInfo.paramsB', { n: num(p.params_b) }) })
  else if (p.params_b_estimate) {
    out.push({ key: 'params', text: t('modelInfo.paramsEstimate', { n: num(p.params_b_estimate) }) })
  }
  if (p.vram_gb) out.push({ key: 'vram', text: t('modelInfo.vram', { gb: num(p.vram_gb) }) })
  if (f?.license) out.push({ key: 'license', text: f.license })
  if (f) {
    out.push({
      key: 'consent',
      text: t(`modelInfo.${CONSENT_KEY[f.consent] ?? 'consentUnknown'}`),
      tone: f.consent === 'explicit' ? 'full' : f.consent === 'partial' ? 'partial' : 'none',
    })
    out.push({
      key: 'disclosed',
      text: t(f.disclosed ? 'modelInfo.disclosedYes' : 'modelInfo.disclosedNo'),
      tone: f.disclosed ? 'full' : 'none',
    })
  }
  return out
})

/** The variant's own source first, then the family's, each address once. */
const links = computed(() => {
  const p = profile.value
  if (!p) return []
  const out: { label: string; url: string }[] = []
  if (p.source) out.push({ label: p.name, url: p.source })
  for (const s of p.family?.sources ?? []) {
    if (s.url && !out.some((o) => o.url === s.url)) out.push(s)
  }
  return out
})
</script>

<style scoped>
/* The body scrolls inside the frame (OverlayFrame caps it at 90vh); on a
   desktop window the facts stand in two columns, so the whole profile,
   sources included, fits a 1440x900 window without scrolling. */
.steckbrief-body {
  min-height: 0;
  overflow-y: auto;
  padding: 0 1.75rem 1.25rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
  scrollbar-width: thin;
  scrollbar-color: var(--surface-4) transparent;
}

.steckbrief-body::-webkit-scrollbar { width: 8px; }
.steckbrief-body::-webkit-scrollbar-track { background: transparent; }
.steckbrief-body::-webkit-scrollbar-thumb {
  background: var(--surface-4);
  border-radius: 4px;
}

.sb-section + .sb-section {
  padding-top: 0.9rem;
  border-top: 1px solid var(--surface-3);
}

.sb-rubric {
  margin: 0 0 0.25rem;
  font-size: 0.72rem;
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: rgba(255, 255, 255, 0.45);
}

.sb-name {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 500;
  color: rgba(255, 255, 255, 0.95);
}

.sb-family {
  margin-top: 0.1rem;
  font-size: 0.85rem;
  color: rgba(255, 255, 255, 0.6);
}

.sb-badges {
  list-style: none;
  display: flex;
  flex-wrap: wrap;
  gap: 0.3rem;
  margin: 0.55rem 0 0;
  padding: 0;
}

.sb-badge {
  padding: 0.1rem 0.5rem;
  border: 1px solid var(--surface-4);
  border-radius: 999px;
  background: var(--surface-1);
  font-size: 0.75rem;
  line-height: 1.5;
  color: rgba(255, 255, 255, 0.75);
}

.sb-badge.tone-full { border-color: rgb(76 175 80 / 0.55); color: rgba(160, 220, 160, 0.95); }
.sb-badge.tone-partial { border-color: rgb(255 179 0 / 0.5); color: rgba(255, 210, 120, 0.95); }
.sb-badge.tone-none { color: rgba(255, 255, 255, 0.55); }

.sb-note {
  margin: 0.55rem 0 0;
  font-size: 0.85rem;
  line-height: 1.45;
  color: rgba(255, 255, 255, 0.75);
}

.sb-facts {
  margin: 0.55rem 0 0;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.6rem 1.5rem;
}

@media (min-width: 680px) {
  .sb-facts {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .sb-fact-wide {
    grid-column: 1 / -1;
  }
}

.sb-facts dt {
  font-size: 0.75rem;
  color: rgba(255, 255, 255, 0.5);
}

.sb-facts dd {
  margin: 0.1rem 0 0;
  font-size: 0.86rem;
  line-height: 1.45;
  color: rgba(255, 255, 255, 0.85);
}

.sb-links {
  list-style: none;
  margin: 0;
  padding: 0;
}

.sb-links a {
  color: #8fb8ff;
  text-decoration: none;
  overflow-wrap: anywhere;
}

.sb-links a:hover {
  text-decoration: underline;
}
</style>
