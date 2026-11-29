import { ref } from 'vue'
import { defineStore } from 'pinia'

/**
 * The pages of the course leaders, as a layer over the page that is open
 * (2026-11-22, as the settings since 2026-09-17): the course overview and a
 * course. App.vue shows the layer while `view` holds one of them; they move
 * between each other here, not through the router, so the page under the
 * layer stays as it was. The admin's functions are tabs of the settings
 * (views/SettingsView.vue; project lead, 2026-11-22: „Kurs ist Kurs, Admin
 * ist Admin“). The addresses /educator and /educator/courses/:id open the
 * same layer over the start page (router/index.ts).
 */
export type LeaderView =
  | { name: 'dashboard' }
  | { name: 'course'; id: number }

export const useLeaderLayerStore = defineStore('leaderLayer', () => {
  const view = ref<LeaderView | null>(null)

  function open(next: LeaderView): void {
    view.value = next
  }

  function close(): void {
    view.value = null
  }

  return { view, open, close }
})
