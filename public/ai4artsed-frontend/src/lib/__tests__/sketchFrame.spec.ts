/**
 * The frame a generated p5.js sketch runs in loads p5 from this server and
 * carries a policy that lets it reach nothing else (UCD-591 F1.9).
 *
 * The frame is built with `srcdoc` under `sandbox="allow-scripts"`: its origin
 * is opaque, so the library is named with the origin of the page that built it,
 * and the policy names that origin as the one script source besides inline code
 * and blob:.
 */
import { describe, it, expect } from 'vitest'
import {
  frameCspMeta,
  P5_VENDOR_PATH,
  p5jsFrame,
  TONE_VENDOR_PATH,
  vendorScriptUrl,
} from '../sketchFrame'

const SKETCH = 'function setup() { createCanvas(100, 100) }'

function headOf(doc: string): string {
  const start = doc.indexOf('<head>') + '<head>'.length
  return doc.slice(start, doc.indexOf('</head>')).trim()
}

describe('p5jsFrame', () => {
  const origin = window.location.origin

  it('names no CDN', () => {
    for (const doc of [p5jsFrame(SKETCH), p5jsFrame(SKETCH, 'card-1')]) {
      expect(doc).not.toMatch(/cdnjs|cloudflare|unpkg|jsdelivr/i)
    }
  })

  it('loads p5 from this server, by the origin of the page that built it', () => {
    const doc = p5jsFrame(SKETCH)
    expect(doc).toContain(`<script src="${origin}/vendor/p5-1.7.0.min.js"><\/script>`)
    expect(P5_VENDOR_PATH).toBe('/vendor/p5-1.7.0.min.js')
  })

  it('carries the policy first in its head, with connect-src none', () => {
    const head = headOf(p5jsFrame(SKETCH))
    expect(head.startsWith('<meta http-equiv="Content-Security-Policy"')).toBe(true)
    expect(head).toContain("connect-src 'none'")
    expect(head).toContain(`script-src 'unsafe-inline' 'unsafe-eval' blob: ${origin};`)
    expect(head).toContain("default-src 'none'")
  })

  it('carries the same policy in the hidden capture frame', () => {
    expect(headOf(p5jsFrame(SKETCH, 'card-1'))).toContain(frameCspMeta(origin))
  })

  it('builds nothing for no code', () => {
    expect(p5jsFrame('')).toBe('')
  })
})

describe('frameCspMeta and vendorScriptUrl', () => {
  it('spell the policy and the library address for a given origin', () => {
    const meta = frameCspMeta('https://lab.example')
    expect(meta).toBe(
      '<meta http-equiv="Content-Security-Policy" content="' +
        "default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval' blob: https://lab.example; " +
        "style-src 'unsafe-inline'; img-src data: blob:; media-src data: blob:; " +
        "worker-src blob:; connect-src 'none';\">",
    )
    expect(vendorScriptUrl(TONE_VENDOR_PATH, 'https://lab.example')).toBe(
      'https://lab.example/vendor/Tone-14.8.49.js',
    )
  })
})
