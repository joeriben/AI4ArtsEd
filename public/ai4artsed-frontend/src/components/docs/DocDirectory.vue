<template>
  <div class="ssot-directory">
    <div class="dir-top-bar">
      <div class="dir-meta">
        <strong>ATELIER · {{ t('docs.tabs.directory') }}</strong>
        <span class="dir-version">{{ formattedVersion }}</span>
      </div>
      <div class="dir-pdfs">
        <a class="dir-pdf-btn" href="/api/docs/pdf/kurzanleitung" target="_blank" rel="noopener">
          {{ t('trashy.pdfQuickGuide') }}
        </a>
        <a class="dir-pdf-btn" href="/api/docs/pdf/handbuch" target="_blank" rel="noopener">
          {{ t('trashy.pdfHandbook') }}
        </a>
      </div>
    </div>

    <!-- Entry / Start View -->
    <section class="dir-card">
      <div class="dir-card-head">
        <router-link to="/" class="dir-place-link" @click="emit('navigate')">
          {{ pick(entry.title) }}
        </router-link>
        <span class="dir-route">/</span>
      </div>
      <p class="dir-sub"><InlineIconText :text="pick(entry.subtitle)" /></p>
      <p class="dir-intro"><InlineIconText :text="pick(entry.intro)" /></p>
      <details class="dir-steps-details">
        <summary>{{ t('trashy.stepsHeading') }} ({{ entry.steps.length }})</summary>
        <ol class="dir-steps">
          <li v-for="(st, idx) in entry.steps" :key="idx">
            <strong><InlineIconText :text="pick(st.label)" />:</strong>
            <InlineIconText :text="pick(st.text)" />
          </li>
        </ol>
      </details>
    </section>

    <!-- 5 Work Areas -->
    <h3 class="dir-section-title">1–5 · Modi</h3>
    <div class="dir-area-grid">
      <section v-for="wa in workAreas" :key="wa.id" class="dir-card">
        <div class="dir-card-head">
          <router-link :to="wa.route" class="dir-place-link" @click="emit('navigate')">
            {{ wa.chapter }} · {{ pick(wa.title) }}
          </router-link>
          <span class="dir-route">{{ wa.route }}</span>
        </div>
        <p class="dir-sub"><InlineIconText :text="pick(wa.subtitle)" /></p>
        <p class="dir-intro"><InlineIconText :text="pick(wa.intro)" /></p>
        <details class="dir-steps-details">
          <summary>{{ t('trashy.stepsHeading') }} ({{ wa.steps.length }})</summary>
          <ol class="dir-steps">
            <li v-for="(st, idx) in wa.steps" :key="idx">
              <strong><InlineIconText :text="pick(st.label)" />:</strong>
              <InlineIconText :text="pick(st.text)" />
            </li>
          </ol>
        </details>
      </section>
    </div>

    <!-- 6 Latent Lab Groups & 28 Instruments -->
    <h3 class="dir-section-title">Latent Lab · 6 Gruppen ({{ instruments.length }} {{ t('trashy.instrumentsHeading') }})</h3>
    <section v-for="grp in groups" :key="grp.id" class="dir-card dir-group-card">
      <div class="dir-card-head">
        <span class="dir-group-title">{{ grp.section_number }} · {{ pick(grp.title) }}</span>
        <span class="dir-route">{{ grp.place_numbers.length }} {{ t('trashy.instrumentsHeading') }}</span>
      </div>
      <p class="dir-sub"><InlineIconText :text="pick(grp.subtitle)" /></p>
      <p class="dir-intro"><InlineIconText :text="pick(grp.intro)" /></p>
      <details class="dir-steps-details">
        <summary>{{ t('trashy.stepsHeading') }} ({{ grp.steps.length }})</summary>
        <ol class="dir-steps">
          <li v-for="(st, idx) in grp.steps" :key="idx">
            <strong><InlineIconText :text="pick(st.label)" />:</strong>
            <InlineIconText :text="pick(st.text)" />
          </li>
        </ol>
      </details>

      <div class="dir-inst-list">
        <div v-for="inst in instrumentsOfGroup(grp.index)" :key="inst.number" class="dir-inst-row">
          <div class="dir-inst-title">
            <router-link :to="inst.route" class="dir-place-link" @click="emit('navigate')">
              {{ pick(inst.title) }}
            </router-link>
            <span class="dir-inst-mod"><InlineIconText :text="pick(inst.modality)" /></span>
          </div>
          <p class="dir-inst-desc"><InlineIconText :text="pick(inst.summary)" /></p>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import ssotUi from '@/generated/ssot_places_ui.json'
import InlineIconText from '@/components/InlineIconText.vue'

interface BiText {
  de: string
  en: string
}

const emit = defineEmits<{ navigate: [] }>()
const { t, locale } = useI18n()

const lang = computed<'de' | 'en'>(() => (locale.value === 'de' ? 'de' : 'en'))
const entry = ssotUi.entry
const workAreas = ssotUi.work_areas
const groups = ssotUi.groups
const instruments = ssotUi.instruments

const formattedVersion = computed(() => {
  const v = String(ssotUi.version || '')
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(v)
  if (!m) return v
  return lang.value === 'de' ? `${m[3]}.${m[2]}.${m[1]}` : v
})

function pick(bi: BiText | null | undefined): string {
  if (!bi) return ''
  return bi[lang.value] || bi.en || bi.de || ''
}

function instrumentsOfGroup(groupIndex: number) {
  return instruments.filter((inst) => inst.group_index === groupIndex)
}
</script>

<style scoped>
.ssot-directory {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.dir-top-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding-bottom: 0.85rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.12);
}

.dir-meta {
  display: flex;
  align-items: baseline;
  gap: 0.65rem;
  font-size: 1rem;
}

.dir-version {
  font-size: 0.82rem;
  color: rgba(255, 255, 255, 0.55);
}

.dir-pdfs {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.dir-pdf-btn {
  display: inline-flex;
  align-items: center;
  padding: 0.4rem 0.8rem;
  border-radius: 6px;
  border: 1px solid rgba(255, 255, 255, 0.22);
  background: rgba(255, 255, 255, 0.05);
  color: rgba(255, 255, 255, 0.9);
  text-decoration: none;
  font-size: 0.84rem;
  transition: background 0.15s ease, border-color 0.15s ease;
}

.dir-pdf-btn:hover {
  background: rgba(76, 175, 80, 0.16);
  border-color: rgba(76, 175, 80, 0.5);
  color: #ffffff;
}

.dir-section-title {
  margin: 0.75rem 0 0.1rem;
  font-size: 1.05rem;
  color: rgba(255, 255, 255, 0.92);
}

.dir-area-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 0.85rem;
}

.dir-card {
  padding: 1rem 1.15rem;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 8px;
}

.dir-card-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.5rem;
}

.dir-place-link {
  color: #81c784;
  font-weight: 600;
  font-size: 0.98rem;
  text-decoration: none;
}

.dir-place-link:hover {
  text-decoration: underline;
}

.dir-group-title {
  font-weight: 600;
  font-size: 1rem;
  color: #ffffff;
}

.dir-route {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.75rem;
  color: rgba(255, 255, 255, 0.45);
}

.dir-sub {
  margin: 0.2rem 0 0.45rem;
  font-size: 0.84rem;
  font-style: italic;
  color: rgba(255, 255, 255, 0.65);
}

.dir-intro {
  margin: 0 0 0.55rem;
  font-size: 0.88rem;
  line-height: 1.55;
  color: rgba(255, 255, 255, 0.84);
}

.dir-steps-details {
  margin-top: 0.35rem;
  font-size: 0.85rem;
  color: rgba(255, 255, 255, 0.8);
}

.dir-steps-details summary {
  cursor: pointer;
  color: rgba(255, 255, 255, 0.72);
  font-weight: 600;
  user-select: none;
}

.dir-steps {
  margin: 0.45rem 0 0;
  padding-inline-start: 1.25rem;
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  line-height: 1.5;
}

.dir-inst-list {
  margin-top: 0.8rem;
  padding-top: 0.65rem;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
}

.dir-inst-row {
  padding: 0.45rem 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}

.dir-inst-row:last-child {
  border-bottom: none;
  padding-bottom: 0;
}

.dir-inst-title {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  margin-bottom: 0.2rem;
}

.dir-inst-mod {
  font-size: 0.8rem;
  color: rgba(255, 255, 255, 0.65);
}

.dir-inst-desc {
  margin: 0;
  font-size: 0.85rem;
  line-height: 1.5;
  color: rgba(255, 255, 255, 0.8);
}
</style>
