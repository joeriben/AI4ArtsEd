import { ref } from 'vue'
import { defineStore } from 'pinia'
import { adminCourseDatesApi } from '@/services/labApi'

/** How often the admin's page asks for the number. */
export const DATE_REQUESTS_EVERY_MS = 60_000

/**
 * The number of date requests that wait for the admin (2026-11-22). App.vue
 * shows it on the gear, for the admin only, and the settings open on the tab
 * "Scheduling" while it is above zero (views/SettingsView.vue). Project lead,
 * 2026-11-22: „Admin bin ich und ihc werde nich ttäglcih Submenüs
 * durchforsten.“
 *
 * Asked for when an admin's sign-in begins (`start`), every minute while the
 * page is in view, and whenever it comes back into view; the tab
 * "Scheduling" sets it from every listing it reads (`set`), so a decision
 * shows on the gear at once. An answer asked for before the last number was
 * set is dropped. A reading that fails keeps the number last read.
 */
export const useDateRequestsStore = defineStore('dateRequests', () => {
  const count = ref(0)
  let timer: ReturnType<typeof setInterval> | null = null
  /** Counts every number set; an answer to an older question is dropped. */
  let generation = 0

  function set(n: number): void {
    generation += 1
    count.value = n
  }

  async function refresh(): Promise<void> {
    const asked = generation
    try {
      const n = (await adminCourseDatesApi.count()).data.requests
      if (asked === generation && timer !== null) set(n)
    } catch (e) {
      console.warn('[date-requests] the number of date requests could not be read', e)
    }
  }

  function onVisible(): void {
    if (document.visibilityState === 'visible') void refresh()
  }

  function start(): void {
    if (timer !== null) return
    timer = setInterval(onVisible, DATE_REQUESTS_EVERY_MS)
    document.addEventListener('visibilitychange', onVisible)
    void refresh()
  }

  function stop(): void {
    if (timer !== null) clearInterval(timer)
    timer = null
    document.removeEventListener('visibilitychange', onVisible)
    set(0)
  }

  return { count, set, refresh, start, stop }
})
