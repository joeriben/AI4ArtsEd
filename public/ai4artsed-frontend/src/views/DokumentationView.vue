<template>
  <!-- The page at /dokumentation shows the same tabs and body as the overlay
       (components/docs/DocumentationTabs.vue). -->
  <div class="docs-page">
    <div class="docs-container">
      <h1>{{ $t('docs.title') }}</h1>
      <DocumentationTabs />
    </div>
  </div>
</template>

<script setup lang="ts">
import DocumentationTabs from '@/components/docs/DocumentationTabs.vue'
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

@media (max-width: 768px) {
  .docs-page {
    padding: 1rem;
  }

  h1 {
    font-size: 1.5rem;
    padding: 1.5rem 1rem 0.5rem;
  }
}
</style>
