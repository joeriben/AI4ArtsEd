import { ref, shallowRef } from 'vue'
import { defineStore } from 'pinia'

/**
 * The window of the quick guide (components/help/QuickGuideWindow.vue): whether
 * it is open, and the place in it where the instrument on the page puts its
 * explanation (components/InstrumentNote.vue).
 */
export const useQuickGuideStore = defineStore('quickGuide', () => {
  const open = ref(false)

  /** Stands while the window shows the page of the instrument somebody is at. */
  const notePlace = shallowRef<HTMLElement | null>(null)

  /** Somebody has asked for the explanation. The guide answers by turning to
   *  the page of the instrument and to the explanation on it, also where it is
   *  open on another page, and takes the wish back. */
  const noteWanted = ref(false)

  function showNote(): void {
    noteWanted.value = true
    open.value = true
  }

  return { open, notePlace, noteWanted, showNote }
})
