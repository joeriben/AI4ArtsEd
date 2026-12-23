<template>
  <!-- The documentation's tab row and body, shared by the overlay
       (components/DokumentationModal.vue, inside OverlayFrame) and the page at
       /dokumentation (views/DokumentationView.vue). Two roots on purpose: the
       row and the body sit directly in the frame's column, so the body scrolls
       under a fixed row. -->
  <div class="tab-nav">
    <button
      v-for="tab in tabs"
      :key="tab.id"
      :class="['tab-button', { active: activeTab === tab.id }]"
      @click="activeTab = tab.id"
    >
      {{ t(tab.labelKey) }}
    </button>
  </div>

  <div class="modal-body">
    <component :is="activeTabComponent" @navigate="emit('navigate')" />

    <div class="disclaimer">
      <p>{{ t('docs.aiDisclaimer') }}</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, type Component } from 'vue'
import { useI18n } from 'vue-i18n'

import DocDirectory from './DocDirectory.vue'
import DocPrinciples from './DocPrinciples.vue'
import DocWelcome from './DocWelcome.vue'
import DocNews from './DocNews.vue'
import DocWorkshop from './DocWorkshop.vue'
import DocLicense from './DocLicense.vue'

interface TextTab {
  id: string
  labelKey: string
}

const props = withDefaults(
  defineProps<{
    initialTab?: string
  }>(),
  { initialTab: 'directory' },
)

const emit = defineEmits<{ navigate: [] }>()
const { t } = useI18n()

const activeTab = ref(props.initialTab || 'directory')
watch(
  () => props.initialTab,
  (next) => {
    if (next && tabComponents[next]) activeTab.value = next
  },
)

const tabs: TextTab[] = [
  { id: 'directory', labelKey: 'docs.tabs.directory' },
  { id: 'welcome', labelKey: 'docs.tabs.welcome' },
  { id: 'principles', labelKey: 'docs.tabs.principles' },
  { id: 'workshop', labelKey: 'docs.tabs.workshop' },
  { id: 'news', labelKey: 'docs.tabs.news' },
  { id: 'license', labelKey: 'docs.tabs.license' },
]

const tabComponents: Record<string, Component> = {
  directory: DocDirectory,
  welcome: DocWelcome,
  principles: DocPrinciples,
  workshop: DocWorkshop,
  news: DocNews,
  license: DocLicense,
}

const activeTabComponent = computed(() => tabComponents[activeTab.value] ?? DocDirectory)
</script>

<style scoped>
/* Tab Navigation */
.tab-nav {
  display: flex;
  gap: 0.5rem;
  padding: 1rem 2rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  flex-shrink: 0;
  overflow-x: auto;
}

.tab-button {
  padding: 0.6rem 1.2rem;
  background: transparent;
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 6px;
  color: rgba(255, 255, 255, 0.7);
  cursor: pointer;
  transition: all 0.3s ease;
  white-space: nowrap;
  font-size: 0.9rem;
}

.tab-button:hover {
  background: rgba(255, 255, 255, 0.05);
  border-color: rgba(255, 255, 255, 0.3);
}

.tab-button.active {
  background: rgba(76, 175, 80, 0.2);
  border-color: #4CAF50;
  color: #4CAF50;
}

/* Icon Tab Buttons */
.tab-button.tab-icon {
  padding: 0.5rem;
  width: 36px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  color: rgba(255, 255, 255, 0.5);
  border-color: rgba(255, 255, 255, 0.15);
}

.tab-button.tab-icon:hover {
  color: rgba(255, 255, 255, 0.8);
  background: rgba(255, 255, 255, 0.05);
  border-color: rgba(255, 255, 255, 0.3);
}

.tab-button.tab-icon.active {
  color: rgba(255, 255, 255, 0.9);
  background: rgba(255, 255, 255, 0.08);
  border-color: rgba(255, 255, 255, 0.4);
}

/* CSS Tooltip for icon tabs */
.tab-button.tab-icon::after {
  content: attr(data-tooltip);
  position: absolute;
  top: calc(100% + 6px);
  left: 50%;
  transform: translateX(-50%);
  padding: 4px 8px;
  background: rgb(var(--surface-2-rgb) / 0.95);
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-radius: 4px;
  font-size: 0.75rem;
  white-space: nowrap;
  color: rgba(255, 255, 255, 0.9);
  pointer-events: none;
  opacity: 0;
  transition: opacity 0.2s ease;
  z-index: 10;
}

.tab-button.tab-icon:hover::after {
  opacity: 1;
}

/* Modal Body */
.modal-body {
  padding: 2rem;
  overflow-y: auto;
  flex: 1;
  color: #ffffff;
}

/* Responsive */
@media (max-width: 768px) {
  .tab-nav {
    padding: 0.75rem 1rem;
  }

  .tab-button {
    padding: 0.5rem 0.75rem;
    font-size: 0.85rem;
  }

  .modal-body {
    padding: 1.5rem;
  }
}
</style>

<!-- Shared styles for child components (unscoped) -->
<style>
/* Tab Content Animation */
.modal-body > * {
  animation: docFadeIn 0.3s ease;
}

@keyframes docFadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}

/* Info Sections */
.info-section {
  margin-bottom: 1.5rem;
}

.info-section h3 {
  color: #ffffff;
  font-size: 1.1rem;
  margin-bottom: 0.5rem;
}

.info-section p {
  color: rgba(255, 255, 255, 0.8);
  line-height: 1.7;
  margin: 0;
}

/* Concept Cards */
.concept-card {
  padding: 1.25rem;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 10px;
  margin-bottom: 1.5rem;
}

.concept-card.highlight {
  background: linear-gradient(135deg, rgba(76, 175, 80, 0.08), rgba(76, 175, 80, 0.03));
  border-color: rgba(76, 175, 80, 0.25);
}

.concept-card h3 {
  margin: 0 0 0.75rem 0;
  color: #ffffff;
  font-size: 1.1rem;
}

.concept-card p {
  margin: 0;
  color: rgba(255, 255, 255, 0.8);
  line-height: 1.7;
}

/* Step Cards */
.step-card {
  padding: 1.25rem;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 10px;
  margin-bottom: 1rem;
}

.step-header {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 0.75rem;
}

.step-view-icon {
  flex-shrink: 0;
  opacity: 0.85;
  color: rgba(255, 255, 255, 0.9);
}

.step-badge {
  width: 28px;
  height: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #4CAF50;
  color: white;
  border-radius: 50%;
  font-weight: 700;
  font-size: 0.85rem;
  flex-shrink: 0;
}

.step-card h3 {
  margin: 0;
  color: #ffffff;
  font-size: 1rem;
}

.step-card p {
  margin: 0;
  color: rgba(255, 255, 255, 0.8);
  line-height: 1.6;
}

.step-card p.note {
  margin-top: 0.75rem;
  padding: 0.5rem 0.75rem;
  background: rgba(76, 175, 80, 0.1);
  border-radius: 4px;
  font-size: 0.9rem;
  color: #4CAF50;
}

.step-image-display {
  display: flex;
  justify-content: center;
  padding: 1rem 0;
  margin-bottom: 0.5rem;
}

.example-box {
  display: flex;
  gap: 0.5rem;
  padding: 0.75rem 1rem;
  background: rgba(255, 255, 255, 0.05);
  border-radius: 6px;
  margin-top: 0.75rem;
  font-size: 0.9rem;
}

.example-box strong {
  color: #4CAF50;
  flex-shrink: 0;
}

.example-box span {
  color: rgba(255, 255, 255, 0.8);
  font-style: italic;
}

/* Mode List */
.mode-list {
  margin-top: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.mode-item {
  padding: 0.75rem 1rem;
  background: rgba(255, 255, 255, 0.03);
  border-radius: 6px;
  border-inline-start: 3px solid #4CAF50;
}

.mode-item-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.mode-item-header .mode-icon {
  color: #4CAF50;
  flex-shrink: 0;
}

.mode-item strong {
  color: #ffffff;
  font-size: 0.95rem;
}

.mode-item p {
  margin: 0.25rem 0 0 0;
  font-size: 0.9rem;
  color: rgba(255, 255, 255, 0.7);
}

/* Concept Section */
.concept-section h2 {
  margin-bottom: 1rem;
}

.concept-section h3 {
  margin-top: 1.5rem;
  margin-bottom: 0.75rem;
  color: rgba(255, 255, 255, 0.9);
  font-size: 1rem;
}

/* Contact in Welcome */
.contact-welcome a {
  color: #4CAF50;
  text-decoration: none;
}

.contact-welcome a:hover {
  text-decoration: underline;
}

/* Principle Cards */
.principle-card {
  background: rgba(255, 255, 255, 0.03);
  border-radius: 10px;
  padding: 1.25rem;
  margin-bottom: 1rem;
  border-inline-start: 3px solid #4CAF50;
}

.principle-header {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 0.75rem;
}

.principle-number {
  width: 28px;
  height: 28px;
  background: #4CAF50;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 0.9rem;
  flex-shrink: 0;
}

.principle-card h3 {
  margin: 0;
  font-size: 1.1rem;
  color: #ffffff;
}

.principle-card p {
  margin: 0;
  color: rgba(255, 255, 255, 0.8);
  line-height: 1.6;
}

.tension-box {
  margin-top: 0.75rem;
  padding: 0.75rem;
  background: rgba(255, 152, 0, 0.15);
  border-radius: 6px;
  border-inline-start: 3px solid #FF9800;
  color: rgba(255, 255, 255, 0.9);
  font-size: 0.9rem;
}

.tension-label {
  color: #FF9800;
  font-weight: 700;
  margin-inline-end: 0.5rem;
}

.circularity-chain {
  margin-top: 0.75rem;
  padding: 0.75rem;
  background: rgba(33, 150, 243, 0.1);
  border-radius: 6px;
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
  color: #2196F3;
  font-weight: 400;
}

/* Experiments Section */
.experiments-section .section-intro {
  color: rgba(255, 255, 255, 0.8);
  margin-bottom: 1.5rem;
  font-size: 1rem;
}

.experiment-card {
  background: rgba(255, 255, 255, 0.03);
  border-radius: 10px;
  padding: 1.25rem;
  margin-bottom: 1rem;
}

.experiment-card.surrealizer { border-inline-start: 3px solid #9C27B0; }
.experiment-card.attention-cartography { border-inline-start: 3px solid #2196F3; }
.experiment-card.feature-probing { border-inline-start: 3px solid #4CAF50; }
.experiment-card.concept-algebra { border-inline-start: 3px solid #FF9800; }
.experiment-card.denoising-archaeology { border-inline-start: 3px solid #FF5722; }
.experiment-card.repeng { border-inline-start: 3px solid #E91E63; }
.experiment-card.model-comparison { border-inline-start: 3px solid #00BCD4; }
.experiment-card.bias-archaeology { border-inline-start: 3px solid #F44336; }
.experiment-card.latent-audio-synth { border-inline-start: 3px solid #FFC107; }
.experiment-card.mmaudio { border-inline-start: 3px solid #E040FB; }
.experiment-card.imagebind-guidance { border-inline-start: 3px solid #7C4DFF; }

/* Licence attribution, at the foot of the cards whose instrument runs on Stable Audio. */
.experiment-card .powered-by {
  margin-top: 1rem;
  padding-top: 0.6rem;
  border-top: 1px solid rgba(255, 255, 255, 0.07);
  color: rgba(255, 255, 255, 0.38);
  font-size: 0.7rem;
  letter-spacing: 0.04em;
}

.lab-section-heading {
  color: rgba(255, 255, 255, 0.9);
  font-size: 1.3rem;
  margin: 2rem 0 0.5rem 0;
  padding-bottom: 0.5rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.experiment-card h3 {
  margin: 0 0 0.5rem 0;
  color: #ffffff;
  font-size: 1.1rem;
}

.experiment-card p {
  margin: 0;
  color: rgba(255, 255, 255, 0.8);
  line-height: 1.5;
}

.experiment-what,
.experiment-why {
  margin-top: 0.75rem;
}

.experiment-what strong,
.experiment-why strong {
  display: block;
  color: #4CAF50;
  font-size: 0.9rem;
  margin-bottom: 0.25rem;
}

.experiment-what p,
.experiment-why p {
  margin: 0;
  color: rgba(255, 255, 255, 0.85);
  line-height: 1.6;
  font-size: 0.95rem;
}

.experiment-example {
  margin-top: 0.75rem;
  padding: 0.75rem;
  background: rgba(255, 255, 255, 0.05);
  border-radius: 6px;
  font-size: 0.9rem;
  color: rgba(255, 255, 255, 0.8);
  font-style: italic;
}

.experiment-example strong {
  color: #81C784;
  font-style: normal;
  margin-inline-end: 0.5rem;
}

.experiment-negative {
  margin-top: 0.75rem;
  padding: 0.75rem;
  background: rgba(147, 51, 234, 0.1);
  border-inline-start: 3px solid rgba(147, 51, 234, 0.5);
  border-radius: 6px;
  font-size: 0.9rem;
  color: rgba(255, 255, 255, 0.8);
}

.experiment-negative strong {
  color: rgba(180, 130, 240, 0.95);
  display: block;
  margin-bottom: 0.25rem;
}

.experiment-negative p {
  margin: 0;
  line-height: 1.6;
}

/* Deep Dive Toggle */
.deep-dive-toggle {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  margin-top: 1rem;
  padding: 0.75rem 1rem;
  background: rgba(59, 130, 246, 0.15);
  border: 1px solid rgba(59, 130, 246, 0.3);
  border-radius: 8px;
  color: rgba(59, 130, 246, 0.95);
  font-size: 0.95rem;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.2s ease;
}

.deep-dive-toggle:hover {
  background: rgba(59, 130, 246, 0.25);
}

.toggle-arrow {
  font-size: 0.8rem;
  opacity: 0.7;
}

.deep-dive-content {
  margin-top: 0.75rem;
  padding: 1.25rem;
  background: rgb(var(--bg-base-rgb) / 0.3);
  border: 1px solid rgba(59, 130, 246, 0.2);
  border-radius: 8px;
}

.deep-dive-content h4 {
  color: rgba(59, 130, 246, 0.95);
  font-size: 1rem;
  margin: 1.25rem 0 0.5rem 0;
}

.deep-dive-content h4:first-child {
  margin-top: 0;
}

.deep-dive-content p {
  color: rgba(255, 255, 255, 0.8);
  line-height: 1.7;
  font-size: 0.9rem;
  margin: 0.5rem 0;
}

/* What an instrument rests on, at the foot of its card. The Latent Lab guide
   carries its first of these from 2026-08-25 (Attention Cartography). */
.experiment-sources {
  margin-top: 0.75rem;
}

.experiment-sources strong {
  color: rgba(255, 255, 255, 0.7);
  font-size: 0.85rem;
  font-weight: 400;
}

.experiment-sources ul {
  list-style: none;
  padding: 0;
  margin: 0.35rem 0 0;
}

.experiment-sources li {
  color: rgba(255, 255, 255, 0.55);
  font-size: 0.8rem;
  line-height: 1.6;
  margin-bottom: 0.3rem;
}

.experiment-sources a {
  color: rgba(59, 130, 246, 0.9);
  text-decoration: none;
  margin-left: 0.3rem;
}

.experiment-sources a:hover {
  text-decoration: underline;
}

.math-diagram {
  background: rgb(var(--bg-base-rgb) / 0.4);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 6px;
  padding: 0.75rem 1rem;
  font-family: 'JetBrains Mono', 'Fira Code', monospace;
  font-size: 0.8rem;
  color: rgba(180, 220, 255, 0.9);
  overflow-x: auto;
  white-space: pre;
  margin: 0.5rem 0;
  line-height: 1.5;
  /* The diagrams are column layouts of LTR formulas. In an RTL locale the
     translated words would otherwise reorder the columns of every line that
     mixes scripts, so the block keeps its own direction. */
  direction: ltr;
  text-align: left;
}

.math-list {
  padding-inline-start: 0.5rem;
  border-inline-start: 2px solid rgba(59, 130, 246, 0.3);
  margin: 0.5rem 0;
}

.math-list p {
  font-size: 0.85rem;
  margin: 0.4rem 0;
}

/* Workshop Tab */
.workshop-intro {
  margin-bottom: 1.5rem;
  color: rgba(255, 255, 255, 0.8);
  font-size: 1rem;
}

.workshop-card {
  background: rgba(255, 255, 255, 0.03);
  border-radius: 10px;
  padding: 1.25rem;
  margin-bottom: 1rem;
}

.workshop-card h3 {
  margin: 0 0 0.75rem 0;
  color: #ffffff;
  font-size: 1rem;
}

.workshop-card ul {
  margin: 0;
  padding-inline-start: 1.25rem;
  color: rgba(255, 255, 255, 0.8);
}

.workshop-card li {
  margin-bottom: 0.5rem;
  line-height: 1.5;
}

/* Canvas Section */
.canvas-section {
  padding: 0.5rem;
}

.canvas-header {
  display: flex;
  align-items: flex-start;
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.canvas-header-icon {
  flex-shrink: 0;
  color: #10b981;
  opacity: 0.9;
}

.canvas-header h2 {
  margin: 0 0 0.5rem 0;
}

.canvas-header .section-intro {
  margin: 0;
}

.canvas-card {
  background: rgba(255, 255, 255, 0.03);
  border-radius: 10px;
  padding: 1.25rem;
  margin-bottom: 1rem;
}

.canvas-card.paradigm { border-inline-start: 3px solid #3b82f6; }
.canvas-card.interception { border-inline-start: 3px solid #8b5cf6; }
.canvas-card.recursive { border-inline-start: 3px solid #f59e0b; }
.canvas-card.nodes { border-inline-start: 3px solid #10b981; }
.canvas-card.target-groups { border-inline-start: 3px solid #06b6d4; }

.canvas-card h3 {
  margin: 0 0 1rem 0;
  color: #ffffff;
  font-size: 1.1rem;
}

.canvas-card p {
  margin: 0 0 0.75rem 0;
  color: rgba(255, 255, 255, 0.8);
  line-height: 1.5;
}

.canvas-card p:last-child {
  margin-bottom: 0;
}

.canvas-card .pragmatic-note {
  font-size: 0.9rem;
  color: rgba(255, 255, 255, 0.7);
  font-style: italic;
}

.canvas-card ul {
  margin: 0.5rem 0 0 0;
  padding-inline-start: 1.25rem;
  color: rgba(255, 255, 255, 0.8);
}

.canvas-card li {
  margin-bottom: 0.5rem;
  line-height: 1.5;
}

.question-list li {
  font-style: italic;
  color: rgba(255, 255, 255, 0.9);
}

/* Contact Box */
.contact-box {
  margin-top: 1.5rem;
  padding: 1.25rem;
  background: rgba(76, 175, 80, 0.1);
  border-radius: 10px;
  text-align: center;
}

.contact-box h3 {
  margin: 0 0 0.5rem 0;
  color: #ffffff;
  font-size: 1rem;
}

.contact-box p {
  margin: 0 0 0.5rem 0;
  color: rgba(255, 255, 255, 0.8);
}

.contact-box a {
  color: #4CAF50;
  text-decoration: none;
  font-weight: 400;
}

.contact-box a:hover {
  text-decoration: underline;
}

/* Disclaimer */
.disclaimer {
  margin-top: 2rem;
  padding: 0.75rem;
  text-align: center;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}

.disclaimer p {
  margin: 0;
  color: rgba(255, 255, 255, 0.5);
  font-size: 0.8rem;
}
</style>
