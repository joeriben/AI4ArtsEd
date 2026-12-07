/**
 * A click on a matrix column (lib/presetColumn) leaves no model of the
 * previous column behind, and a reasoning level after a model id
 * (lib/modelPlace.splitModelEffort, #131) is read the way the backend reads it.
 */
import { describe, it, expect } from 'vitest'
import { columnRoleValues } from '../presetColumn'
import { modelShort, providerOf, splitModelEffort } from '../modelPlace'
import { bareName } from '@/composables/useModelRegister'

const ROLES = [
  'CHAT_HELPER_MODEL', 'STAGE1_TEXT_MODEL', 'IMAGE_ANALYSIS_MODEL',
  'KNOWLEDGE_PROCESSING_MODEL',
] as const

describe('columnRoleValues', () => {
  it('sets every role the column names', () => {
    expect(columnRoleValues({
      CHAT_HELPER_MODEL: 'openrouter/google/gemini-4-neon',
      STAGE1_TEXT_MODEL: 'openrouter/mistralai/mistral-large-4-0',
      IMAGE_ANALYSIS_MODEL: 'local/qwen3-vl:2b',
      KNOWLEDGE_PROCESSING_MODEL: 'openrouter/google/gemini-4-neon',
    }, ROLES)).toEqual({
      CHAT_HELPER_MODEL: 'openrouter/google/gemini-4-neon',
      STAGE1_TEXT_MODEL: 'openrouter/mistralai/mistral-large-4-0',
      IMAGE_ANALYSIS_MODEL: 'local/qwen3-vl:2b',
      KNOWLEDGE_PROCESSING_MODEL: 'openrouter/google/gemini-4-neon',
    })
  })

  it('empties a language role the column leaves out, so no foreign knowledge model stays', () => {
    // The AWS Bedrock column names no model; the Mistral knowledge model set
    // by the column before must not stay behind.
    const values = columnRoleValues({ IMAGE_ANALYSIS_MODEL: 'local/qwen3-vl:2b' }, ROLES)
    expect(values.KNOWLEDGE_PROCESSING_MODEL).toBe('')
    expect(values.CHAT_HELPER_MODEL).toBe('')
    expect(values.STAGE1_TEXT_MODEL).toBe('')
  })

  it('leaves the image analysis model alone where the column names none', () => {
    const values = columnRoleValues({}, ROLES)
    expect('IMAGE_ANALYSIS_MODEL' in values).toBe(false)
    expect(columnRoleValues(undefined, ROLES).KNOWLEDGE_PROCESSING_MODEL).toBe('')
  })
})

describe('splitModelEffort', () => {
  it('takes a known level after one space off the id', () => {
    expect(splitModelEffort('mistral/zai-glm-5-3 low')).toEqual({ base: 'mistral/zai-glm-5-3', effort: 'low' })
    expect(splitModelEffort('mistral/mistral-large-4-0 high')).toEqual({ base: 'mistral/mistral-large-4-0', effort: 'high' })
  })

  it('leaves an id without a level, with an unknown token, or with spaces inside as it is', () => {
    expect(splitModelEffort('mistral/zai-glm-5-3')).toEqual({ base: 'mistral/zai-glm-5-3', effort: null })
    expect(splitModelEffort('mistral/zai-glm-5-3 fast')).toEqual({ base: 'mistral/zai-glm-5-3 fast', effort: null })
    expect(splitModelEffort('two words low')).toEqual({ base: 'two words low', effort: null })
    expect(splitModelEffort('low')).toEqual({ base: 'low', effort: null })
    expect(splitModelEffort('')).toEqual({ base: '', effort: null })
  })

  it('keeps the level in the shown name and out of the provider', () => {
    const t = (key: string) => key
    expect(modelShort('mistral/mistral-large-4-0 low')).toBe('mistral-large-4-0 low')
    expect(modelShort('openrouter/google/gemini-4-neon')).toBe('google/gemini-4-neon')
    expect(providerOf('mistral/mistral-large-4-0 low', t)).toBe('mistral')
  })
})

describe('bareName with reasoning effort', () => {
  it('strips trailing effort levels before extracting the bare model id', () => {
    expect(bareName('mistral/deepseek-v4-1-flash-1017 none')).toBe('deepseek-v4-1-flash-1017')
    expect(bareName('openrouter/deepseek/deepseek-v4.1-flash-1017 none')).toBe('deepseek-v4.1-flash-1017')
    expect(bareName('mistral/mistral-large-4-0 low')).toBe('mistral-large-4-0')
  })
})
