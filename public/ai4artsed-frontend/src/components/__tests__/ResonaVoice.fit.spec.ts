// Fitting the turn to its room, against a layout drawn by hand.
//
// jsdom lays nothing out, so the geometry place() reads is given here: the
// surface is 1200 x 800, a line is 25 px, and the human's question above the
// words wraps to three lines in the platform's column and to two once the
// column has widened to the third rung. The stack of sentences loses 10 px per
// rung. With the open line at 0.55 of the height and 24 px of air above the
// turn, 416 px are there for the whole of what stands above the line.
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { mount } from '@vue/test-utils'
import ResonaVoice, { type VoiceUtterance, type VoiceCoupling } from '../ResonaVoice.vue'

const user = (id: number, text: string): VoiceUtterance => ({ id, role: 'user', text })
const said = (id: number, text: string): VoiceUtterance => ({ id, role: 'assistant', text, liftable: true })

const LINE = 25
const ROOT = { width: 1200, height: 800 }

function wideOf(el: Element | null): number {
  const turn = el?.closest('.turn') as HTMLElement | null
  const v = turn ? parseFloat(turn.style.getPropertyValue('--voice-wide')) : NaN
  return Number.isFinite(v) ? v : 1
}
function rungIndex(wide: number): number {
  return Math.round((wide - 1) / 0.16)
}

/** Lines of the human's question at a column width. */
let answerLines: (wide: number) => number
/** Full height of the stack's content at a column width. */
let stackFull: (wide: number) => number

function turnTop(el: Element): number {
  const turn = el.closest('.turn') as HTMLElement | null
  return turn ? parseFloat(turn.style.top) || 0 : 0
}
function stackShown(stack: HTMLElement): number {
  const cap = parseFloat(stack.style.maxHeight)
  const full = stack.children.length ? stackFull(wideOf(stack)) : 0
  return Number.isFinite(cap) ? Math.min(full, cap) : full
}
function liveStack(el: Element): HTMLElement | null {
  const turn = el.closest('.turn')
  return turn ? (turn.querySelector('.turn-body:not(.turn-leaving) .sent-stack') as HTMLElement | null) : null
}
function rect(top: number, height: number, left = 0, width = 0): DOMRect {
  return new DOMRect(left, top, width, height)
}

const proto = HTMLElement.prototype
let restore: (() => void) | null = null

beforeEach(() => {
  answerLines = (wide) => (wide >= 1.32 ? 2 : 3)
  stackFull = (wide) => 360 - 10 * rungIndex(wide)
  const rectSpy = vi.spyOn(proto, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) {
    if (this.classList.contains('resona-voice')) return rect(0, ROOT.height, 0, ROOT.width)
    const top = turnTop(this)
    const above = this.closest('.turn')?.querySelector('.turn-body:not(.turn-leaving) .turn-answer.above')
      ? answerLines(wideOf(this)) * LINE : 0
    if (this.classList.contains('turn')) return rect(top, 0)
    if (this.classList.contains('sent-stack')) return rect(top + above, stackShown(this))
    if (this.classList.contains('turn-writing')) {
      const stack = liveStack(this)
      return rect(top + above + (stack ? stackShown(stack) : 0), 40)
    }
    return rect(0, 0)
  })
  Object.defineProperty(proto, 'scrollHeight', {
    configurable: true,
    get(this: HTMLElement) {
      return this.classList.contains('sent-stack') && this.children.length ? stackFull(wideOf(this)) : 0
    },
  })
  restore = () => {
    rectSpy.mockRestore()
    delete (proto as unknown as Record<string, unknown>).scrollHeight
  }
})
afterEach(() => {
  restore?.()
  restore = null
})

/** One frame of placement, the way the loop and a resize both ask for it. */
function frame() {
  window.dispatchEvent(new Event('resize'))
}

describe('ResonaVoice — fitting the turn to its room', () => {
  it('settles on one rung when a wider column takes a line off the question above', async () => {
    // The 60 Hz flicker of 2026-11-24: the room handed to the fit was measured
    // after the human's question, and the question wraps differently on every
    // rung. On the platform's own rung it took three lines and the sentences
    // needed the third rung; on the third rung it took two, the room grew by a
    // line, the fit ran again from the first rung, found that it fitted there,
    // and the next frame measured three lines again.
    const w = mount(ResonaVoice, {
      props: { trail: [user(0, 'Eine lange Frage über drei Zeilen.'), said(1, 'Eine Antwort.')] },
      attachTo: document.body,
    })
    await w.vm.$nextTick()
    const turn = w.find('.turn').element as HTMLElement
    const seen: number[] = []
    for (let i = 0; i < 8; i++) {
      frame()
      seen.push(wideOf(turn.querySelector('.sent-stack')))
    }
    // 75 + 360 and 75 + 350 do not fit in 416; 50 + 340 does.
    expect(seen).toEqual(Array(8).fill(1.32))
    w.unmount()
  })

  it('writes no rung while nothing it is measured from has changed', async () => {
    const w = mount(ResonaVoice, {
      props: { trail: [user(0, 'Eine lange Frage über drei Zeilen.'), said(1, 'Eine Antwort.')] },
      attachTo: document.body,
    })
    await w.vm.$nextTick()
    frame()
    const turn = w.find('.turn').element as HTMLElement
    const writes = vi.spyOn(turn.style, 'setProperty')
    for (let i = 0; i < 6; i++) frame()
    expect(writes).not.toHaveBeenCalled()
    writes.mockRestore()
    w.unmount()
  })

  it('fits again when the words that stand change', async () => {
    const w = mount(ResonaVoice, {
      props: { trail: [user(0, 'Eine lange Frage über drei Zeilen.'), said(1, 'Eine Antwort.')] },
      attachTo: document.body,
    })
    await w.vm.$nextTick()
    frame()
    expect(wideOf(w.find('.sent-stack').element)).toBe(1.32)
    // A short reply: the platform's own rung holds it.
    stackFull = () => 100
    await w.setProps({ trail: [user(0, 'Eine lange Frage über drei Zeilen.'), said(1, 'Kurz.')] })
    frame()
    expect(wideOf(w.find('.sent-stack').element)).toBe(1)
    w.unmount()
  })

  it('writes place and thread at an object only when they change', async () => {
    const anchorRect = new DOMRect(100, 120, 80, 60)
    const w = mount(ResonaVoice, {
      props: {
        trail: [user(0, 'Was ist das?'), { ...said(1, 'Ein Stein.'), anchorId: 'a' }],
        anchors: [{ id: 'a', getRect: () => anchorRect }],
      },
      attachTo: document.body,
    })
    await w.vm.$nextTick()
    frame()
    const turn = w.find('.turn').element as HTMLElement
    const path = w.find('.faden').element as SVGPathElement
    expect(turn.style.left).not.toBe('')
    expect(path.getAttribute('d')).not.toBe('')
    const styleProto = Object.getPrototypeOf(turn.style) as object
    const leftSet = vi.spyOn(styleProto as { left: string }, 'left', 'set')
    const topSet = vi.spyOn(styleProto as { top: string }, 'top', 'set')
    const dSet = vi.spyOn(path, 'setAttribute')
    for (let i = 0; i < 6; i++) frame()
    expect(leftSet).not.toHaveBeenCalled()
    expect(topSet).not.toHaveBeenCalled()
    expect(dSet).not.toHaveBeenCalled()
    // The object moves: the turn and the thread follow it.
    anchorRect.y = 200
    frame()
    expect(topSet).toHaveBeenCalledTimes(1)
    expect(dSet).toHaveBeenCalledTimes(1)
    leftSet.mockRestore()
    topSet.mockRestore()
    dSet.mockRestore()
    w.unmount()
  })
})

// ---------------------------------------------------------------------------
// AT AN OBJECT, AND A TURN LONGER THAN ITS ROOM
// ---------------------------------------------------------------------------

const cut = (text: string): string[] =>
  text.split(/(?<=[.!?])\s+/).map(t => t.trim()).filter(Boolean)
function sounding(text: string, index: number, id: number): VoiceCoupling {
  const parts = cut(text)
  return {
    piece: { key: id, index, text: parts[index] ?? '', total: parts.length, durationMs: 900 },
    askedKey: null,
    pendingKey: null,
    speakingKey: id,
    blockedKey: null,
    segment: cut,
  }
}
const LONG = 'Eins hier. Zwei hier.\n\nDrei hier. Vier hier.'

describe('ResonaVoice — fitting at an object', () => {
  it('keeps the column width and narrows only the air and the leading', async () => {
    stackFull = () => 2000
    const anchorRect = new DOMRect(100, 120, 80, 60)
    const w = mount(ResonaVoice, {
      props: {
        trail: [user(0, 'Was ist das?'), { ...said(1, LONG), anchorId: 'a' }],
        anchors: [{ id: 'a', getRect: () => anchorRect }],
      },
      attachTo: document.body,
    })
    await w.vm.$nextTick()
    frame()
    const turn = w.find('.turn').element as HTMLElement
    expect(turn.style.getPropertyValue('--voice-wide')).toBe('1')
    expect(turn.style.getPropertyValue('--voice-air')).toBe('0.14em')
    expect(turn.style.getPropertyValue('--voice-lead')).toBe('1.35')
    w.unmount()
  })
})

describe('ResonaVoice — a turn longer than its room', () => {
  for (const [name, extra] of [
    ['Contesting', { coupling: sounding(LONG, 1, 1) }],
    ['stepParagraphs', { stepParagraphs: true }],
  ] as const) {
    it(`never scrolls on ${name}: the foot fades out`, async () => {
      stackFull = () => 2000
      const w = mount(ResonaVoice, {
        props: { trail: [user(0, 'Frage.'), said(1, LONG)], ...extra },
        attachTo: document.body,
      })
      await w.vm.$nextTick()
      frame()
      const stack = w.find('.sent-stack').element as HTMLElement
      expect(stack.classList.contains('scrolls')).toBe(false)
      expect(stack.style.maxHeight).not.toBe('')
      expect(stack.style.getPropertyValue('mask-image')
        || stack.style.getPropertyValue('-webkit-mask-image')).toContain('linear-gradient(180deg')
      w.unmount()
    })
  }
})
