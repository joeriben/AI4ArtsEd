/**
 * The band under a picture on paper: on the left the AI marking, where the
 * session shows it, and the platform's name; on the right how the picture was
 * made. It stands on the print sheet (lib/printMedia.ts) and under the pictures
 * of the PDF export (components/SessionExportView.vue), drawn here once for both.
 *
 * Which parts of the record it carries is the course leader's setting
 * (components/LeaderSettings.vue); a part the run does not record stays away.
 * The words of a run are parts of the setting as well and stand below the band,
 * on the print sheet alone: the export prints them with the rest of the run.
 */
import i18n, { getLanguageDir } from '@/i18n'
import { profileFor, registerLoaded } from '@/composables/useModelRegister'
import { disclosureAddress, runAddress, signOf, type Sign } from '@/composables/useMediaDisclosure'
import { HELD_ADDRESS } from '@/lib/downloadMedia'
import generatedLetters from '@/assets/ai-sign/ai_generated_black.svg'
import modifiedLetters from '@/assets/ai-sign/ai_modified_black.svg'

/** The parts of the record, in the order the settings name them
 *  (devserver/my_app/lab/print_band.py). */
export const BAND_PARTS = ['original', 'interception', 'model', 'numbers', 'date'] as const
export type BandPart = (typeof BAND_PARTS)[number]

/** What a run records about one of its media
 *  (devserver/my_app/services/run_sheet.py). */
export interface RunSheet {
  made_at?: string | null
  /** The ids the run names its model by, the nearest first. */
  models?: string[]
  seed?: number | null
  steps?: number | null
  cfg?: number | null
  /** What was written, what Prompt Interception made of it, and the text the
   *  model received. */
  original?: string
  interception?: string
  prompt?: string
}

/** The record of the medium at this address, or of the last one of its `kind`
 *  in the run where the page holds the bytes; empty where there is none. */
export async function runSheet(url: string, runId?: string | null, kind = 'image'): Promise<RunSheet> {
  const address = runAddress('sheet', null, undefined, url) || runAddress('sheet', runId, kind, undefined)
  if (!address) return {}
  try {
    const answer = await fetch(address)
    return answer.ok ? await answer.json() : {}
  } catch {
    return {}
  }
}

/** Which sign a medium of a run gets on paper. Bytes the page holds are a
 *  medium a run made (lib/downloadMedia.ts), and so is one the server cannot
 *  be asked about under a run's address. */
export async function signOnPaper(url: string): Promise<Sign | null> {
  const held = HELD_ADDRESS.test(url)
  try {
    return (await signOf(url)) ?? (held ? 'generated' : null)
  } catch {
    return held || disclosureAddress(null, undefined, url) ? 'generated' : null
  }
}

/** One label with its value; a value alone has no label. */
export interface BandEntry { label?: string; value: string }

/** The lines at the right end of the band. */
export async function bandLines(sheet: RunSheet, parts: readonly BandPart[]): Promise<BandEntry[][]> {
  const { t } = i18n.global
  const locale = i18n.global.locale.value
  const lines: BandEntry[][] = []
  if (parts.includes('numbers')) {
    const number = new Intl.NumberFormat(locale, { maximumFractionDigits: 2, useGrouping: false })
    const line = ([['steps', sheet.steps], ['cfg', sheet.cfg], ['seed', sheet.seed]] as const)
      .flatMap(([key, value]) => typeof value === 'number'
        ? [{ label: t(`printBand.${key}`), value: number.format(value) }]
        : [])
    if (line.length) lines.push(line)
  }
  if (parts.includes('model') && sheet.models?.length) {
    await registerLoaded()
    for (const id of sheet.models) {
      const name = profileFor(id, t)?.name
      if (!name) continue
      lines.push([{ label: t('printBand.model'), value: name }])
      break
    }
  }
  if (parts.includes('date') && sheet.made_at) {
    const when = new Date(sheet.made_at)
    if (!isNaN(when.getTime())) {
      lines.push([{
        value: when.toLocaleString(locale, {
          day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit',
        }),
      }])
    }
  }
  return lines
}

/** The width of the picture on an A4 sheet, in mm. The band is drawn in this
 *  measure and scales with the picture it stands under. */
export const BAND_WIDTH = 186

const PT = 25.4 / 72
const INK = '#111'
const PALE = '#8a8a8a'
const LETTERS = {
  generated: { src: generatedLetters, ratio: 1146.43 / 128.63 },
  modified: { src: modifiedLetters, ratio: 993.41 / 128.63 },
}
const NAME = 'UNESCO Chair in Digital Culture and Arts in Education'

/** The band as a picture and its height in mm at BAND_WIDTH, or null where the
 *  browser draws none. */
export async function drawBand(
  lines: BandEntry[][], sign: Sign | null, dpi = 600,
): Promise<{ url: string; height: number } | null> {
  const canvas = document.createElement('canvas')
  const ctx = canvas.getContext('2d')
  if (!ctx) return null
  const face = getComputedStyle(document.documentElement).getPropertyValue('--font-sans').trim() || 'sans-serif'
  const letters = sign ? LETTERS[sign] : null
  const text = lines.flat().map((e) => `${e.label ?? ''} ${e.value}`).join(' ')
  const [mark] = await Promise.all([
    letters ? loaded(letters.src).catch(() => null) : null,
    ...[400, 700].map((weight) =>
      document.fonts?.load(`${weight} 20px ${face}`, `AiTELIER ${NAME} ${text}`).catch(() => undefined)),
  ])

  // The baselines, in mm from the lower edge of the picture.
  const first = 10.2
  const pitch = 6.75
  const nameLine = mark ? 19.7 : first
  const chairLine = nameLine + 4.5
  const height = Math.max(chairLine, first + pitch * (lines.length - 1)) + 6.7

  const scale = dpi / 25.4
  canvas.width = Math.round(BAND_WIDTH * scale)
  canvas.height = Math.round(height * scale)
  ctx.scale(scale, scale)
  ctx.fillStyle = '#fff'
  ctx.fillRect(0, 0, BAND_WIDTH, height)
  ctx.textBaseline = 'alphabetic'
  ctx.textAlign = 'left'
  ctx.direction = 'ltr'
  const font = (size: number, weight = 400) => { ctx.font = `${weight} ${size}px ${face}` }

  if (mark && letters) ctx.drawImage(mark, 0, 6.5, 5.4 * letters.ratio, 5.4)

  // The name as it stands on the start page (views/LandingView.vue).
  const em = 15.5 * PT
  const small = em * 0.45
  const spaced = (word: string, x: number): number => {
    for (const letter of word) {
      ctx.fillText(letter, x, nameLine)
      x += ctx.measureText(letter).width + em * 0.05
    }
    return x
  }
  ctx.fillStyle = INK
  font(em, 700)
  // The foot of the A reaches a little left of where it is set.
  const after = spaced('A', Math.max(0, ctx.measureText('A').actualBoundingBoxLeft))
  spaced('TELIER', after - small * 0.17)
  font(small, 700)
  ctx.fillText('i', after - small * 0.44, nameLine - small * 0.95)
  ctx.fillStyle = PALE
  font(8 * PT)
  ctx.fillText(NAME, 0, chairLine)
  const free = BAND_WIDTH - ctx.measureText(NAME).width - 8

  // Each line from its right end, smaller where it would reach the left side.
  const locale = i18n.global.locale.value
  lines.forEach((line, row) => {
    const measured = (k: number, draw: boolean): number => {
      let x = BAND_WIDTH
      for (const [i, { label, value }] of [...line].reverse().entries()) {
        if (i) x -= 4 * k
        font(11 * PT * k, label ? 700 : 400)
        x -= ctx.measureText(value).width
        ctx.fillStyle = label ? INK : PALE
        // A date reads in the direction of its language; numbers and the names
        // of models do not turn.
        ctx.direction = label ? 'ltr' : getLanguageDir(locale)
        if (draw) ctx.fillText(value, x, first + pitch * row)
        if (!label) continue
        const said = label.toLocaleUpperCase(locale)
        font(9.2 * PT * k)
        x -= ctx.measureText(said).width + 1.1 * k
        ctx.fillStyle = PALE
        if (draw) ctx.fillText(said, x, first + pitch * row)
      }
      return BAND_WIDTH - x
    }
    measured(Math.min(1, free / measured(1, false)), true)
  })
  return { url: canvas.toDataURL('image/png'), height }
}

function loaded(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const picture = new Image()
    picture.onload = () => resolve(picture)
    picture.onerror = () => reject(new Error(src))
    picture.src = src
  })
}
