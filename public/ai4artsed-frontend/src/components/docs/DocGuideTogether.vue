<template>
  <section class="guide-section">
    <h2>{{ t('docs.guideTogether.title') }}</h2>
    <p>{{ t('docs.guideTogether.introBody') }}</p>

    <div class="concept-card">
      <h3>{{ t('docs.guideTogether.turnTitle') }}</h3>
      <p>{{ t('docs.guideTogether.turnBody') }}</p>
    </div>

    <div class="concept-card">
      <h3>{{ t('docs.guideTogether.bringTitle') }}</h3>
      <p>{{ t('docs.guideTogether.bringBody') }}</p>
    </div>

    <div class="concept-card">
      <h3>{{ t('docs.guideTogether.cardsTitle') }}</h3>
      <p>{{ t('docs.guideTogether.cardsBody') }}</p>
    </div>

    <div class="concept-card">
      <h3>{{ t('docs.guideTogether.planTitle') }}</h3>
      <p>{{ t('docs.guideTogether.planBody') }}</p>
    </div>
  </section>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n'

const { t } = useI18n()
</script>
