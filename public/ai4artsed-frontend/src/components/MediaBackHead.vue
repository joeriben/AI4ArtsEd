<!--
  MediaBackHead — the heading of ONE section on the back of a card, and the
  small sign that copies that section.

  Every section of the record (reason, perspective, the words as they were
  written, the interception, the adaption, the setting, the checks) is a text
  somebody may want to take with them, and each had no way out but selecting it
  by hand across a card that turns on a hold. The sign is the platform's copy
  sign (the one in `MediaInputBox`) at the size of the heading, and it puts the
  section's text where every copy button of the platform puts it: into the
  platform's hand (`useAppClipboard`), which every paste button reads. It also
  writes the text to the system clipboard where the browser allows it, so the
  section can be pasted outside the platform too.

  Root element and class are the heading's own (`mcb-label`, styled by
  `MediaCardBack`), so a page that lays a heading out of this has the same rules
  as before. A section with no text to take (`text` left out) has no sign.
-->
<template>
  <div class="mcb-label mcb-head">
    <span class="mcb-head-text">{{ label }}</span>
    <button
      v-if="text"
      type="button"
      class="mcb-copy"
      :title="t('mediaInput.copy')"
      :aria-label="t('mediaInput.copy')"
      @click.stop="copySection"
    >
      <svg xmlns="http://www.w3.org/2000/svg" height="14" viewBox="0 -960 960 960" width="14" fill="currentColor">
        <path d="M360-240q-33 0-56.5-23.5T280-320v-480q0-33 23.5-56.5T360-880h360q33 0 56.5 23.5T800-800v480q0 33-23.5 56.5T720-240H360Zm0-80h360v-480H360v480ZM200-80q-33 0-56.5-23.5T120-160v-560h80v560h440v80H200Zm160-240v-480 480Z" />
      </svg>
    </button>
  </div>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { useAppClipboard } from '@/composables/useAppClipboard'

const props = defineProps<{
  /** What the section is called. */
  label: string
  /** What the sign copies: the section's text as it stands. */
  text?: string
}>()

const { t } = useI18n()
const { copy } = useAppClipboard()

function copySection() {
  if (!props.text) return
  copy(props.text)
  // The platform's hand already holds it; the system clipboard is the second
  // place, and a browser that refuses it (no secure context, no permission) does
  // not make the first one fail.
  void navigator.clipboard?.writeText(props.text).catch(() => undefined)
}
</script>

<style scoped>
.mcb-head { display: flex; align-items: center; gap: 0.4rem; }
.mcb-copy {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0;
  border: none;
  background: transparent;
  color: rgba(230, 230, 230, 0.5);
  cursor: pointer;
  line-height: 0;
}
.mcb-copy:hover,
.mcb-copy:focus-visible { color: rgba(230, 230, 230, 0.95); }
</style>
