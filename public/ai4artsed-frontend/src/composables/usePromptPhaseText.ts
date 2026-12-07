/**
 * Shared human-readable prompt phase line for chat surfaces (`Together`,
 * `Contesting`, `Help`), derived from `useLlmConnection()`.
 *
 * Paired with the canonical `.wait-ring` at the active reply spot (`ResonaVoice.vue`,
 * `ChatOverlay.vue`), while the elapsed-seconds clock stands in `LlmConnectionStatus.vue`.
 */
import { computed, type ComputedRef } from 'vue'
import { useI18n } from 'vue-i18n'
import { useLlmConnection } from './useRunPlace'

export function usePromptPhaseText(): { promptPhaseText: ComputedRef<string> } {
  const { t } = useI18n()
  const { connection } = useLlmConnection()

  const promptPhaseText = computed<string>(() => {
    const c = connection.value
    if (c.status !== 'active') return ''
    switch (c.phase) {
      case 'connecting':
        return t('llmStatus.phaseConnecting')
      case 'checking_image':
        return t('llmStatus.phaseCheckingImage')
      case 'thinking':
        return t('llmStatus.phaseThinking')
      case 'searching':
        return t('llmStatus.phaseSearching')
      case 'reading':
        return c.count === 1
          ? t('llmStatus.phaseReadingOne')
          : t('llmStatus.phaseReadingMany', { count: Math.max(2, c.count) })
      case 'checking':
        return t('llmStatus.phaseChecking')
      case 'writing':
      default:
        return ''
    }
  })

  return { promptPhaseText }
}
