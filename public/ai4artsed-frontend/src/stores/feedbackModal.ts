import { ref } from 'vue'
import { defineStore } from 'pinia'

/**
 * State of the in-app beta feedback dialog (`components/FeedbackModal.vue`).
 * Mirrors `stores/leaderLayer.ts`: opened from the single menu entry in
 * `components/SignInField.vue` for signed-in course leaders and admins, and
 * closed on sign-out in `App.vue`.
 */
export const useFeedbackModalStore = defineStore('feedbackModal', () => {
  const open = ref(false)

  function show(): void {
    open.value = true
  }

  function close(): void {
    open.value = false
  }

  return { open, show, close }
})
