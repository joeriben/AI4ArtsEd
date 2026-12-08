/**
 * Shared human-readable prompt phase line for chat surfaces (`Together`,
 * `Contesting`, `Help`), derived from `useLlmConnection()`.
 *
 * Paired with the canonical `.wait-ring` at the active reply spot (`ResonaVoice.vue`,
 * `ChatOverlay.vue`), while the elapsed-seconds clock stands in `LlmConnectionStatus.vue`.
 *
 * `promptSteps` are the rows of `TurnStepList.vue`: once a chat turn has reached
 * its first step, the steps stand at the reply spot in place of the phase line,
 * one numbered row per step with what it searched, opened or started and how long
 * it took. The footer keeps the
 * step number and the turn's clock. While the answer is written there are none.
 */
import { computed, type ComputedRef } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  useLlmConnection,
  useRunOf,
  type RunOwner,
  type TurnStep,
  type TurnStepCall,
} from './useRunPlace'

/** One run of text in a step row; `tone` picks its colour. */
export interface PromptStepSegment {
  text: string
  tone: 'kind' | 'plain' | 'muted'
}

export interface PromptStepRow {
  key: string
  /** The footer's step number; null on the row of a later call inside a step. */
  n: number | null
  segments: PromptStepSegment[]
  /** Seconds to show at the end of the row; null for none. */
  seconds: number | null
  running: boolean
}

/** Longest object shown; the server already bounds what it sends. */
const OBJECT_SHOWN = 56
/** Acts whose object is a query or a question, set in quotation marks. */
const QUOTED_ACTS = new Set(['search', 'ask'])

function shortened(text: string): string {
  return text.length <= OBJECT_SHOWN ? text : `${text.slice(0, OBJECT_SHOWN - 1)}…`
}

export interface PromptPhaseOptions {
  /** The stream this reply spot opened (the `runOwner` it gave `sseEvents` or
   *  `chatTurn`). Without one, the stream the footer shows. */
  owner?: () => RunOwner | null
  /** Keep the rows while the answer is written, on a surface where no streamed
   *  text takes their place (Help shows the reply once it is whole). */
  keepWhileWriting?: boolean
}

export function usePromptPhaseText(options: PromptPhaseOptions = {}): {
  promptPhaseText: ComputedRef<string>
  promptSteps: ComputedRef<PromptStepRow[]>
} {
  const { t, te } = useI18n()
  const connection = options.owner ? useRunOf(options.owner) : useLlmConnection().connection

  /** `te` looks in the current locale only; `t` falls back to English. */
  function known(key: string): boolean {
    return te(key) || te(key, 'en')
  }

  function kindLabel(kind: string, count: number): string {
    const key = `llmStatus.steps.kinds.${kind}`
    return known(key) ? t(key, count) : kind
  }

  function countText(act: string, count: number): string {
    const key = `llmStatus.steps.count.${act}`
    return known(key) ? t(key, { count }, count) : String(count)
  }

  /** "Label: object, object, 2 searches" per kind, in the order the kinds first ran. */
  function callSegments(calls: TurnStepCall[]): PromptStepSegment[] {
    const groups = new Map<string, { act: string; group: TurnStepCall[] }>()
    for (const c of calls) {
      const g = groups.get(c.kind)
      if (g) g.group.push(c)
      else groups.set(c.kind, { act: c.act, group: [c] })
    }
    const out: PromptStepSegment[] = []
    for (const [kind, { act, group }] of groups) {
      if (out.length) out.push({ text: ' · ', tone: 'muted' })
      out.push({ text: `${kindLabel(kind, group.length)}: `, tone: 'kind' })
      const named = group.filter((c) => c.object)
      named.forEach((c, i) => {
        if (i > 0) out.push({ text: ', ', tone: 'plain' })
        const obj = shortened(c.object as string)
        out.push({
          text: QUOTED_ACTS.has(c.act) ? t('llmStatus.steps.quoted', { text: obj }) : obj,
          tone: 'plain',
        })
        if (c.outcome === 'miss') {
          out.push({ text: ` ${t('llmStatus.steps.noHits')}`, tone: 'muted' })
        } else if (c.outcome === 'failed') {
          out.push({ text: ` ${t('llmStatus.steps.failed')}`, tone: 'muted' })
        }
      })
      // A call without an object is counted; one that failed is counted as
      // failed, so a refused generation does not read as requested.
      const unnamed = group.filter((c) => !c.object)
      const unnamedFailed = unnamed.filter((c) => c.outcome === 'failed').length
      const unnamedDone = unnamed.length - unnamedFailed
      if (unnamedDone > 0) {
        if (named.length) out.push({ text: ', ', tone: 'plain' })
        out.push({ text: countText(act, unnamedDone), tone: 'plain' })
      }
      if (unnamedFailed > 0) {
        if (named.length || unnamedDone > 0) out.push({ text: ', ', tone: 'plain' })
        out.push({ text: `${unnamedFailed} ${t('llmStatus.steps.failed')}`, tone: 'muted' })
      }
    }
    return out
  }

  function stepSegments(s: TurnStep): PromptStepSegment[] {
    const out: PromptStepSegment[] = []
    if (s.returned > 0) {
      out.push({ text: `${t('llmStatus.steps.sourceCheck')}: `, tone: 'kind' })
      out.push({
        text: t('llmStatus.steps.draftReturned', { count: s.returned }, s.returned),
        tone: 'plain',
      })
    }
    const calls = callSegments(s.calls)
    if (calls.length) {
      if (out.length) out.push({ text: ' · ', tone: 'muted' })
      out.push(...calls)
    }
    if (s.refused > 0) {
      if (out.length) out.push({ text: ' · ', tone: 'muted' })
      out.push({ text: `${t('llmStatus.steps.limitReached')}: `, tone: 'kind' })
      out.push({
        text: t('llmStatus.steps.notMade', { count: s.refused }, s.refused),
        tone: 'plain',
      })
    }
    return out
  }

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

  const promptSteps = computed<PromptStepRow[]>(() => {
    const c = connection.value
    if (c.status !== 'active' || !c.steps.length) return []
    // The answer takes the spot once it is written. A tool round can write a
    // line before its tools and so set the phase to writing; while those
    // tools run, the list stands.
    const last = c.steps[c.steps.length - 1]!
    if (c.phase === 'writing' && !options.keepWhileWriting && last.now !== 'tools') return []
    const rows: PromptStepRow[] = []
    for (const s of c.steps) {
      const segments = stepSegments(s)
      if (s.now === null) {
        rows.push({ key: `s${s.n}`, n: s.n, segments, seconds: s.seconds, running: false })
      } else if (s.now === 'tools') {
        rows.push({ key: `s${s.n}`, n: s.n, segments, seconds: c.stepSeconds, running: true })
      } else if (segments.length) {
        // A later call inside the step: after a returned draft, or the answer
        // once the budget is spent. The step's line stands without a time, and
        // the call runs on its own line under it.
        rows.push({ key: `s${s.n}`, n: s.n, segments, seconds: null, running: false })
        rows.push({
          key: `s${s.n}.${s.part}`,
          n: null,
          segments: [{
            text: s.now === 'answer' ? t('llmStatus.steps.answer') : t('llmStatus.steps.computing'),
            tone: 'plain',
          }],
          seconds: c.partSeconds,
          running: true,
        })
      } else {
        rows.push({
          key: `s${s.n}`,
          n: s.n,
          segments: [{ text: t('llmStatus.steps.computing'), tone: 'plain' }],
          seconds: c.stepSeconds,
          running: true,
        })
      }
    }
    return rows
  })

  return { promptPhaseText, promptSteps }
}
