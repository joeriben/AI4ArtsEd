/**
 * Where a text names a model (lib/modelNames.ts): the name as it is written,
 * the size that decides between the members of a generation, and the longer
 * name that is not the shorter one.
 */
import { describe, expect, it } from 'vitest'
import { buildModelNames } from '@/lib/modelNames'

const VARIANTS = {
  'qwen3:4b': { name: 'Qwen 3', params_b: 4 },
  'qwen3:8b': { name: 'Qwen 3', params_b: 8.2 },
  'qwen3.5:9b': { name: 'Qwen 3.5', params_b: 9 },
  'gemma-4-e4b': { name: 'Gemma 4', params_b: 4.5 },
  'gemma-4-12b': { name: 'Gemma 4', params_b: 11.95 },
  'gpt-4': { name: 'GPT-4' },
  'gpt-4o': { name: 'GPT-4o' },
  'gpt-4.1': { name: 'GPT-4.1' },
  sd35_large: { name: 'Stable Diffusion 3.5 Large', params_b: 8.1 },
  flux2: { name: 'FLUX.2 [dev]', params_b: 32 },
  'clip-vit-large-patch14': { name: 'CLIP ViT-L/14' },
}
const ALIASES = {
  concept_algebra: 'sd35_large',
  p5js_code: '@active_coding_model',
  'Qwen/Qwen3-8B': 'qwen3:8b',
  'SD 3.5': 'sd35_large',
  CLIP: 'clip-vit-large-patch14',
}
const FAMILIES = { qwen_llm: { names: ['Qwen'] }, stable_diffusion: { names: ['Stable Diffusion'] } }
const { hits } = buildModelNames(VARIANTS, ALIASES, {}, FAMILIES)
const named = (text: string) => hits(text).map(h => [text.slice(h.start, h.end), h.keys])

describe('modelNames', () => {
  it('finds a name however its parts are joined', () => {
    for (const text of ['Qwen3 8B', 'Qwen 3 8b', 'qwen3:8b', 'Qwen/Qwen3-8B', 'Qwen 3 (China 2025) 8.2b']) {
      expect(named(text).map(h => h[1]), text).toEqual([['qwen3:8b']])
    }
    expect(named('FLUX.2 [dev]')).toEqual([['FLUX.2 [dev]', ['flux2']]])
    expect(named('CLIP ViT-L/14')).toEqual([['CLIP ViT-L/14', ['clip-vit-large-patch14']]])
  })

  it('reads the size after the name, with the bracket of country and year or without', () => {
    expect(named('Gemma 4 E4B')).toEqual([['Gemma 4 E4B', ['gemma-4-e4b']]])
    expect(named('Gemma 4 (USA 2026) 12b')).toEqual([['Gemma 4 (USA 2026) 12b', ['gemma-4-12b']]])
    expect(named('Qwen 3 (China 2025) 8,2b')).toEqual([['Qwen 3 (China 2025) 8,2b', ['qwen3:8b']]])
  })

  it('keeps every member where the text names the generation alone', () => {
    expect(named('Qwen 3 answered')).toEqual([['Qwen 3', ['qwen3:4b', 'qwen3:8b']]])
  })

  it('does not take the beginning of a longer name for a name', () => {
    expect(named('GPT-4o')).toEqual([['GPT-4o', ['gpt-4o']]])
    expect(named('GPT-4.1')).toEqual([['GPT-4.1', ['gpt-4.1']]])
    expect(named('Qwen 3.5 9B')).toEqual([['Qwen 3.5 9B', ['qwen3.5:9b']]])
    expect(named('Qwen 3.7')).toEqual([['Qwen', ['family:qwen_llm']]])
  })

  it('takes the name of a whole series for its family', () => {
    expect(named('Stable Diffusion 3 and Qwen')).toEqual([
      ['Stable Diffusion', ['family:stable_diffusion']], ['Qwen', ['family:qwen_llm']],
    ])
  })

  it('takes a name that is a word only in its own capitals', () => {
    expect(named('a video clip, the CLIP rows, CLIP-Block')).toEqual([
      ['CLIP', ['clip-vit-large-patch14']], ['CLIP', ['clip-vit-large-patch14']],
    ])
  })

  it('finds every name of a sentence and ends at the full stop', () => {
    expect(named('GPT-4 and SD 3.5 did not answer. GPT-4.')).toEqual([
      ['GPT-4', ['gpt-4']], ['SD 3.5', ['sd35_large']], ['GPT-4', ['gpt-4']],
    ])
  })

  it('takes the id of a config only where the id itself is printed', () => {
    expect(named('Concept Algebra')).toEqual([])
    expect(named('concept_algebra')).toEqual([['concept_algebra', ['sd35_large']]])
    expect(named('p5js_code')).toEqual([])
  })
})
