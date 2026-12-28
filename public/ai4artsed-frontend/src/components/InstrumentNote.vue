<!--
  InstrumentNote — the explanation of an instrument of the Latent Lab: what it
  rests on, the models it is running, the research with its titles.

  The instrument owns the text, because parts of it follow what is set there
  (the chosen models, the preset, how many items a run draws). It is READ in one
  place, the window of the quick guide (components/help/QuickGuideWindow.vue), on
  the page of this instrument. On the instrument stands the line that opens it,
  at the foot of the preparing column.

  Registered in docs/ELEMENT_STRUCTURE_REGISTRY.md.
-->
<template>
  <div class="note-way">
    <button type="button" class="note-open" aria-haspopup="dialog" @click="guide.showNote()">
      <svg viewBox="0 -960 960 960" width="20" height="20" fill="currentColor" aria-hidden="true">
        <path d="M560-564v-68q33-14 67.500-21t72.500-7q26 0 51 4t49 10v64q-24-9-48.500-13.500T700-600q-38 0-73 9.500T560-564Zm0 220v-68q33-14 67.500-21t72.500-7q26 0 51 4t49 10v64q-24-9-48.500-13.500T700-380q-38 0-73 9t-67 27Zm0-110v-68q33-14 67.500-21t72.500-7q26 0 51 4t49 10v64q-24-9-48.500-13.500T700-490q-38 0-73 9.500T560-454ZM260-320q47 0 91.500 10.500T440-278v-394q-41-24-87-36t-93-12q-36 0-71.500 7T120-692v396q35-12 69.500-18t70.500-6Zm260 42q44-21 88.500-31.500T700-320q36 0 70.500 6t69.500 18v-396q-33-14-68.500-21t-71.500-7q-47 0-93 12t-87 36v394Zm-40 118q-48-38-104-59t-116-21q-42 0-82.500 11T100-198q-21 11-40.500-1T40-234v-482q0-11 5.500-21T62-752q46-24 96-36t102-12q58 0 113.500 15T480-740q51-30 106.500-45T700-800q52 0 102 12t96 36q11 5 16.500 15t5.500 21v482q0 23-19.500 35t-40.500 1q-37-20-77.500-31T700-240q-60 0-116 21t-104 59ZM280-494Z" />
      </svg>
      <span>{{ label }}</span>
    </button>
    <div hidden>
      <Teleport :to="guide.notePlace ?? 'body'" :disabled="!guide.notePlace || !onPage">
        <div class="lab-note"><slot /></div>
      </Teleport>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onActivated, onDeactivated, ref } from 'vue'
import { useQuickGuideStore } from '@/stores/quickGuide'

defineProps<{
  /** The line's words, the heading the instrument gives its references. */
  label: string
}>()

const guide = useQuickGuideStore()

/** Some instruments stay mounted behind the one somebody has gone on to
 *  (`<KeepAlive>` in views/compare_hub.vue and views/latent_lab/crossmodal_lab.vue). */
const onPage = ref(true)

onActivated(() => { onPage.value = true })
onDeactivated(() => { onPage.value = false })
</script>

<style scoped>
.note-way {
  flex: 0 0 auto;
  margin-top: auto;
}

.note-open {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  width: 100%;
  min-height: 40px;
  padding: 0.3rem 0.7rem;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 8px;
  background: transparent;
  color: rgba(255, 255, 255, 0.88);
  font: inherit;
  font-size: var(--flow-fs-sub);
  text-align: start;
  cursor: pointer;
}

.note-open:hover {
  background: rgba(255, 255, 255, 0.05);
  color: #ffffff;
}

.note-open:focus-visible {
  outline: 2px solid #ffffff;
  outline-offset: -2px;
}

.note-open svg {
  flex: 0 0 auto;
}
</style>
