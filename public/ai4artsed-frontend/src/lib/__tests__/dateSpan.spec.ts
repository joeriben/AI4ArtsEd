/**
 * The time of a course's date in the reader's language (lib/dateSpan.ts,
 * 2026-11-21), with the reader's time zone (2026-11-22).
 */
import { describe, it, expect } from 'vitest'
import { momentText, spanText, timeText, zoneText } from '../dateSpan'

// Built in this machine's time zone, so the written form does not depend on it.
const at = (day: number, hour: number, minute = 0, month = 11) => new Date(2026, month, day, hour, minute).toISOString()
const z = (iso: string, locale = 'de') => ` ${zoneText(iso, locale)}`

describe('spanText', () => {
  it('names a time zone', () => {
    expect(zoneText(at(8, 13), 'de')).not.toBe('')
  })

  it('writes the end of a span within one day as a time, with the zone after it', () => {
    expect(spanText(at(8, 13), at(8, 16), 'de')).toEqual({ from: '08.12.2026, 13:00', to: `16:00${z(at(8, 16))}` })
  })

  it('writes the end with its day where the span ends on another day', () => {
    expect(spanText(at(8, 20), at(9, 2), 'de')).toEqual({ from: '08.12.2026, 20:00', to: `09.12.2026, 02:00${z(at(9, 2))}` })
  })

  it('writes a span within one day as two times where asked to', () => {
    expect(spanText(at(8, 13), at(8, 14), 'de', true)).toEqual({ from: '13:00', to: `14:00${z(at(8, 14))}` })
    expect(spanText(at(8, 23), at(9, 1), 'de', true)).toEqual({ from: '08.12.2026, 23:00', to: `09.12.2026, 01:00${z(at(9, 1))}` })
  })

  it('names the zone of the start too where it is another one', () => {
    const from = at(20, 12, 0, 2)  // March, before the change to summer time in Europe
    const to = at(30, 12, 0, 2)
    const s = spanText(from, to, 'de')
    if (zoneText(from, 'de') === zoneText(to, 'de')) {
      expect(s.from).toBe(momentText(from, 'de', false))
    } else {
      expect(s.from).toBe(`${momentText(from, 'de', false)}${z(from)}`)
    }
  })

  it('follows the language of the reader', () => {
    expect(spanText(at(8, 13), at(8, 16), 'en')).toEqual({
      from: momentText(at(8, 13), 'en', false), to: `${timeText(at(8, 16), 'en')}${z(at(8, 16), 'en')}`,
    })
  })

  it('writes a moment with its zone', () => {
    expect(momentText(at(8, 13), 'de')).toBe(`08.12.2026, 13:00${z(at(8, 13))}`)
  })
})
