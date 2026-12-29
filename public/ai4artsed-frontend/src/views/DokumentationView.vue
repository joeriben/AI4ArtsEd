<template>
  <!-- The licence of the software; reached from the menu under the paragraph
       sign in the header (App.vue). -->
  <div class="docs-page">
    <div class="docs-container">
      <h1>ATELIER</h1>
      <div class="docs-body">
        <DocLicense />

        <div class="disclaimer">
          <p>{{ t('docs.aiDisclaimer') }}</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n'

import DocLicense from '@/components/docs/DocLicense.vue'

const { t } = useI18n()
</script>

<style scoped>
.docs-page {
  min-height: 100%;
  background: var(--bg-base);
  padding: 2rem;
  color: #ffffff;
}

.docs-container {
  max-width: 1000px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 8px;
}

h1 {
  font-size: 2rem;
  font-weight: 700;
  margin: 0;
  padding: 2rem 2rem 0.5rem;
  color: #ffffff;
}

.docs-body {
  padding: 2rem;
}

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

@media (max-width: 768px) {
  .docs-page {
    padding: 1rem;
  }

  h1 {
    font-size: 1.5rem;
    padding: 1.5rem 1rem 0.5rem;
  }

  .docs-body {
    padding: 1.5rem;
  }
}
</style>
