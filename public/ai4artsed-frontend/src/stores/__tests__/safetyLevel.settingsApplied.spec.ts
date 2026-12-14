/**
 * The installation's filter level is set in the settings, a layer over the
 * page (App.vue). Applying them asks the level again (stores/safetyLevel.ts,
 * lib/settingsApplied.ts): until 2026-12-11 the header showed the level from
 * before until the page was reloaded.
 */
import { describe, it, expect, beforeEach, vi, type Mock } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'

vi.mock('axios', () => ({ default: { get: vi.fn() } }))

import axios from 'axios'
import { useSafetyLevelStore } from '../safetyLevel'
import { settingsApplied } from '@/lib/settingsApplied'

const get = axios.get as unknown as Mock

beforeEach(() => {
  get.mockReset()
  setActivePinia(createPinia())
})

describe('safety level after the settings are applied', () => {
  it('asks the level again and shows the new one', async () => {
    const safety = useSafetyLevelStore()
    get.mockResolvedValueOnce({ data: { safety_level: 'kids' } })
    await safety.fetchLevel()
    expect(safety.level).toBe('kids')

    get.mockResolvedValueOnce({ data: { safety_level: 'research' } })
    settingsApplied()
    await vi.waitFor(() => expect(safety.level).toBe('research'))
    expect(safety.resolved).toBe(true)
    expect(get).toHaveBeenLastCalledWith(
      expect.stringContaining('/api/settings/safety-level'),
      { withCredentials: true },
    )
  })
})
