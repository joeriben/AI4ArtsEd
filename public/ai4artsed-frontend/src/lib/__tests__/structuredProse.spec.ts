import { describe, it, expect } from 'vitest'
import { parseInlineRuns, parseStructuredProse, splitTextWithUrls } from '../structuredProse'

describe('structuredProse', () => {
  it('formats *italic*, **bold**, `code` and _(note)_ without touching literal prompt asterisks', () => {
    const runs = parseInlineRuns(
      'Distinction between artistic *solutions* and **artistic *problems*** in „a person feeling *“ _(see p. 4)_',
    )
    expect(runs.some(r => r.em && r.text === 'solutions')).toBe(true)
    expect(runs.some(r => r.strong && !r.em && r.text === 'artistic ')).toBe(true)
    expect(runs.some(r => r.strong && r.em && r.text === 'problems')).toBe(true)
    expect(runs.map(r => r.text).join('')).toContain('„a person feeling *“')
    expect(runs.some(r => r.muted && r.text === '(see p. 4)')).toBe(true)
  })

  it('splits paragraphs, bullet lists, numbered lists and subheads cleanly', () => {
    const blocks = parseStructuredProse([
      '### The Four Sequential Criteria (pp. 5–6)',
      '',
      'The authors propose four levels:',
      '',
      '1. **Objectivity**: Does the artwork spring from an identifiable line?',
      '2. **Orientation**: Is it preserved for future artists?',
      '',
      '- **Opera**: theory preceding practice (Kivy).',
      '- **Fluxus**: evolving lineages.',
    ].join('\n'))

    expect(blocks.map(b => b.type)).toEqual(['subhead', 'p', 'ol', 'ul'])
    if (blocks[2]?.type === 'ol') {
      expect(blocks[2].items).toHaveLength(2)
      expect(blocks[2].items[0]?.marker).toBe('1.')
    }
    if (blocks[3]?.type === 'ul') {
      expect(blocks[3].items).toHaveLength(2)
    }
  })

  it('extracts embedded http(s) links from bibliographic quelle strings without trailing periods', () => {
    const parts = splitTextWithUrls(
      'Humanities and Social Sciences Communications (Springer Nature), https://doi.org/10.1057/s41599-026-08964-5.',
    )
    expect(parts).toEqual([
      { text: 'Humanities and Social Sciences Communications (Springer Nature), ' },
      { text: 'https://doi.org/10.1057/s41599-026-08964-5', href: 'https://doi.org/10.1057/s41599-026-08964-5' },
      { text: '.' },
    ])
  })
})
