/**
 * Both frames of the code sandbox, p5.js and Tone.js, load their library from
 * this server and carry a policy that lets the generated code reach nothing
 * else (UCD-591 F1.9).
 */
import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import CodeSandbox from '../CodeSandbox.vue'

vi.mock('vue-i18n', async (importOriginal) => ({
  ...(await importOriginal<typeof import('vue-i18n')>()),
  useI18n: () => ({ t: (key: string) => key }),
}))

function frameOf(kind: 'p5js' | 'tonejs', code: string): string {
  const wrapper = mount(CodeSandbox, { props: { kind, code } })
  const srcdoc = wrapper.get('iframe').attributes('srcdoc') ?? ''
  wrapper.unmount()
  return srcdoc
}

function headOf(doc: string): string {
  const start = doc.indexOf('<head>') + '<head>'.length
  return doc.slice(start, doc.indexOf('</head>')).trim()
}

describe('CodeSandbox frames', () => {
  const origin = window.location.origin

  it('the Tone.js frame loads Tone from this server and names no CDN', () => {
    const doc = frameOf('tonejs', 'const synth = new Tone.Synth().toDestination()')
    expect(doc).toContain(`<script src="${origin}/vendor/Tone-14.8.49.js"><\/script>`)
    expect(doc).not.toMatch(/cdnjs|cloudflare|unpkg|jsdelivr/i)
  })

  it('the p5.js frame loads p5 from this server and names no CDN', () => {
    const doc = frameOf('p5js', 'function setup() { createCanvas(100, 100) }')
    expect(doc).toContain(`<script src="${origin}/vendor/p5-1.7.0.min.js"><\/script>`)
    expect(doc).not.toMatch(/cdnjs|cloudflare|unpkg|jsdelivr/i)
  })

  it.each(['p5js', 'tonejs'] as const)(
    'the %s frame carries the policy first in its head, with connect-src none',
    (kind) => {
      const head = headOf(frameOf(kind, 'let x = 1'))
      expect(head.startsWith('<meta http-equiv="Content-Security-Policy"')).toBe(true)
      expect(head).toContain("connect-src 'none'")
      expect(head).toContain(`blob: ${origin};`)
    },
  )
})
