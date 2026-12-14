<template>
  <section class="concept-section">
    <h2>{{ t('docs.principles.heading') }}</h2>
    <p>{{ t('docs.principles.intro') }}</p>

    <div class="principle-card">
      <div class="principle-header">
        <span class="principle-number">1</span>
        <h3>{{ t('docs.principles.complexityTitle') }}</h3>
      </div>
      <p>{{ t('docs.principles.complexityBody') }}</p>
    </div>

    <div class="principle-card">
      <div class="principle-header">
        <span class="principle-number">2</span>
        <h3>{{ t('docs.principles.integrationTitle') }}</h3>
      </div>
      <p>{{ t('docs.principles.integrationBody') }}</p>
    </div>

    <div class="principle-card">
      <h3>{{ t('docs.principles.areasTitle') }}</h3>
      <p>{{ t('docs.principles.areasIntro') }}</p>
      <ul>
        <li>{{ t('docs.principles.areaTogether') }}</li>
        <li>{{ t('docs.principles.areaPersona') }}</li>
        <li>{{ t('docs.principles.areaFlow') }}</li>
        <li>{{ t('docs.principles.areaLatentLab') }}</li>
        <li>{{ t('docs.principles.areaCanvas') }}</li>
      </ul>
    </div>

    <div class="principle-card">
      <h3>{{ t('docs.principles.provenanceTitle') }}</h3>
      <p>{{ t('docs.principles.provenanceBody') }}</p>
    </div>
  </section>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n'

const { t } = useI18n()
</script>
