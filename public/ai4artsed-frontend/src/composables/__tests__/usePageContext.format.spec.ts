/**
 * What Help reads of a page's text fields (formatPageContextForLLM).
 *
 * A rewritten prompt or an English image prompt runs to ~2,300 characters
 * (measured 2026-11-24 on two real runs). The page context cut them at 150 to
 * 300, so Help read the first sentence of a prompt it was asked about. A text
 * now passes whole up to PAGE_CONTEXT_TEXT_LIMIT and is cut only above it.
 */
import { describe, it, expect } from 'vitest'
import {
  formatPageContextForLLM,
  PAGE_CONTEXT_TEXT_LIMIT,
  type PageContent,
} from '../usePageContext'

const FIELDS = [
  ['inputText', 'Eingabe'],
  ['contextPrompt', 'Kontext-Prompt'],
  ['interceptionResult', 'Transformiert'],
  ['imageAnalysisResult', 'Bildanalyse'],
] as const

/** A text of `length` characters whose last characters are recognisable. */
function textOf(length: number, end: string): string {
  return 'a'.repeat(length - end.length) + end
}

function format(pageContent: PageContent): string {
  return formatPageContextForLLM({ activeViewType: 'text_transformation', pageContent }, '/t2x')
}

describe('formatPageContextForLLM: text fields', () => {
  it('limit is 6000 characters', () => {
    expect(PAGE_CONTEXT_TEXT_LIMIT).toBe(6000)
  })

  it.each(FIELDS)('passes a 2,500-character %s whole', (field, label) => {
    const text = textOf(2500, 'END-OF-PROMPT')
    const out = format({ [field]: text })
    expect(out).toContain(`${label}: "${text}"`)
  })

  it.each(FIELDS)('passes %s of exactly the limit whole', (field, label) => {
    const text = textOf(PAGE_CONTEXT_TEXT_LIMIT, 'LAST')
    expect(format({ [field]: text })).toContain(`${label}: "${text}"`)
  })

  it.each(FIELDS)('cuts %s above the limit', (field, label) => {
    const text = textOf(PAGE_CONTEXT_TEXT_LIMIT + 500, 'BEYOND')
    const out = format({ [field]: text })
    expect(out).toContain(`${label}: "${text.substring(0, PAGE_CONTEXT_TEXT_LIMIT)}..."`)
    expect(out).not.toContain('BEYOND')
  })

  it('passes all four fields whole side by side', () => {
    const page: PageContent = {}
    for (const [field] of FIELDS) page[field] = textOf(2500, `END-${field}`)
    const out = format(page)
    for (const [field, label] of FIELDS) expect(out).toContain(`${label}: "${page[field]}"`)
  })
})

describe('models and their role on the page', () => {
  it('names the models, the choice and the role, with the tool to ask', () => {
    const out = format({
      activeModels: ['model_a', 'model_b'],
      availableModels: ['model_a', 'model_b', 'model_c'],
      activeRoleId: 'role_x',
    })
    expect(out).toContain('Modelle auf dieser Seite: model_a, model_b')
    expect(out).toContain('Zur Wahl stehende Modelle: model_a, model_b, model_c')
    expect(out).toContain('Technische Rolle der Modelle: role_x')
    expect(out).toContain('lookup_model')
  })

  it('says nothing about models where the page names none', () => {
    const out = format({ inputText: 'x', activeModels: [], availableModels: [], activeRoleId: null })
    expect(out).not.toContain('Modelle')
    expect(out).not.toContain('lookup_model')
  })
})
