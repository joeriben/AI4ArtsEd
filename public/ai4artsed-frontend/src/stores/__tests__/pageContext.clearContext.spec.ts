/**
 * A view clears only the context it set (stores/pageContext.ts, UCD-502).
 *
 * The unmount hooks of the view going can run after the view coming has set
 * its context: onUnmounted is flushed after the render that ran the next
 * view's setup. A clear without a guard wiped the newcomer's context, and Help
 * answered as if it stood on no page.
 */
import { describe, it, expect, beforeEach } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { usePageContextStore } from '../pageContext'

describe('pageContext.clearContext', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('leaves the context of a view that has replaced the one clearing', () => {
    const store = usePageContextStore()
    store.setPageContext({ activeViewType: 'x2x_flow', pageContent: {} })
    // The next view mounts and sets its context ...
    store.setPageContext({ activeViewType: 'ai_persona', pageContent: {}, ephemeral: true })
    // ... and only then does the old view's unmount run.
    store.clearContext('x2x_flow')
    expect(store.activeViewType).toBe('ai_persona')
    expect(store.ephemeral).toBe(true)
    expect(store.context?.activeViewType).toBe('ai_persona')
  })

  it('clears the context of the view that set it', () => {
    const store = usePageContextStore()
    store.setPageContext({
      activeViewType: 'ai_persona', pageContent: { inputText: 'x' }, ephemeral: true,
      offer: { label: 'a', question: 'b' },
    })
    store.clearContext('ai_persona')
    expect(store.context).toBeNull()
    expect(store.ephemeral).toBe(false)
    expect(store.offer).toBeNull()
    expect(store.pageContent).toEqual({})
  })

  it('clears whatever stands when no view type is named', () => {
    const store = usePageContextStore()
    store.setPageContext({ activeViewType: 'canvas_workflow', pageContent: {} })
    store.clearContext()
    expect(store.context).toBeNull()
  })
})

const VIEWS = import.meta.glob('../../views/**/*.vue', {
  query: '?raw', import: 'default', eager: true,
}) as Record<string, string>

describe('views clearing the page context', () => {
  it('every view names the view type it clears', () => {
    const clearing = Object.entries(VIEWS).filter(([, src]) => src.includes('clearContext('))
    expect(clearing.length).toBeGreaterThan(30)
    const unnamed = clearing
      .filter(([, src]) => /clearContext\(\s*\)/.test(src))
      .map(([path]) => path)
    expect(unnamed).toEqual([])
  })
})
