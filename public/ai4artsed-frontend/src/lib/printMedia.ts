import i18n, { getLanguageDir } from '@/i18n'
import { signWish, signedAddress, type SignWish } from '@/lib/aiSign'
import { HELD_ADDRESS, signBlob } from '@/lib/downloadMedia'
import {
  BAND_WIDTH, bandLines, drawBand, runSheet, signOnPaper, type BandPart, type RunSheet,
} from '@/lib/printBand'
import { useLabAuthStore } from '@/stores/labAuth'
import { getActivePinia } from 'pinia'

/** What a page knows about a picture beyond its address. */
export interface PrintKnown {
  /** The run it came from, and as what the run holds it, for a picture whose
   *  bytes the page holds itself: a sketch's still is `p5` there. */
  runId?: string | null
  kind?: string
}

/**
 * A picture onto paper: a document of its own with the picture in it, which
 * prints itself once the picture has loaded. Rule 13 — this stood in six
 * places character for character until 2026-10-10 (three comparison views,
 * the favourites bar, the Canvas drawer, the direct view), and the Flow wrote
 * a document of its own for the same thing. The document is written here
 * rather than the address opened as a page: a browser refuses to OPEN a
 * `data:` address (a sketch's picture, a captured frame) in a window of its
 * own, and shows it inside a page it was given. The button itself is `print`
 * of MediaActionBar; a surface that answers it calls this.
 *
 * Since 2026-12-23 the document is an A4 sheet: the picture, the band below it
 * (lib/printBand.ts) and the words of the run. The marking stands on the band
 * and the picture is the stored one. Where the course leader has the band off,
 * the picture stands alone, as the signed copy where the session shows the sign.
 */
export function printMedia(url: string | null | undefined, known: PrintKnown = {}): void {
  if (!url) return
  // The window is opened inside the press: a browser refuses one that opens
  // after something was waited for.
  const printWindow = window.open('', '_blank')
  if (!printWindow) return
  printWindow.document.title = 'ai4artsed'
  const parts = getActivePinia() ? useLabAuthStore().printBand : null
  if (parts) void printSheet(printWindow, url, parts, known)
  else printPicture(printWindow, url)
}

function printPicture(printWindow: Window, url: string): void {
  const doc = printWindow.document
  const picture = doc.createElement('img')
  picture.style.maxWidth = '100%'
  picture.onload = () => printWindow.print()
  doc.body.appendChild(picture)
  const wish = signWish()
  if (!wish) picture.src = url
  else if (!HELD_ADDRESS.test(url)) {
    // Where the signed copy is not to be had, the picture as it is stored.
    picture.onerror = () => {
      picture.onerror = null
      picture.src = url
    }
    picture.src = signedAddress(url, wish)
  }
  else void signedHeld(url, wish).then((address) => { picture.src = address })
}

async function signedHeld(url: string, wish: SignWish): Promise<string> {
  try {
    const { blob } = await signBlob(await (await fetch(url)).blob(), wish)
    return URL.createObjectURL(blob)
  } catch {
    return url
  }
}

/** How high a picture may stand, in mm: with the words of the run below the
 *  band, and without them. */
const TALLEST = { withWords: 186, alone: 236 }

/** The lines a text gets on the sheet, so that everything stays on one page.
 *  Prompt Interception writes long texts: what does not fit ends in "…". */
const LINES = { original: 3, interception: 5, single: 8 }

const SHEET = `
  @page { size: A4 portrait; margin: 0 }
  * { box-sizing: border-box; margin: 0 }
  html { background: #fff; -webkit-print-color-adjust: exact; print-color-adjust: exact }
  .sheet { width: 210mm; height: 296mm; padding: 16mm 12mm 0; overflow: hidden; color: #1c1c1c }
  .picture { display: block; margin: 0 auto }
  .band { display: block; width: ${BAND_WIDTH}mm }
  .words { border-top: 0.25mm solid #d9d9d9; padding-top: 4.5mm; display: grid;
    grid-template-columns: 35mm 1fr; column-gap: 5mm; row-gap: 3.6mm; font-size: 10.5pt; line-height: 1.42 }
  .words h2 { font-size: 7.6pt; font-weight: 400; letter-spacing: 0.06em; line-height: 1.3; padding-top: 0.75mm; color: #8a8a8a }
  .words p { display: -webkit-box; -webkit-box-orient: vertical; overflow: hidden; overflow-wrap: anywhere }
`

interface Words { label: string; text: string; lines: number }

/** The texts under the band, as many as are switched on and recorded. */
function wordsOf(sheet: RunSheet, parts: readonly BandPart[]): Words[] {
  const { t } = i18n.global
  const written = parts.includes('original') ? sheet.original || sheet.prompt || '' : ''
  const intercepted = parts.includes('interception') ? sheet.interception || '' : ''
  const both = !!written && !!intercepted
  const words: Words[] = []
  if (written) {
    words.push({
      // Words nothing was made of are the prompt, as on the back of a card.
      label: t(sheet.interception ? 'x2xFlow.backOriginalLabel' : 'resonaMediaCard.promptLabel'),
      text: written,
      lines: both ? LINES.original : LINES.single,
    })
  }
  if (intercepted) {
    words.push({
      label: t('x2xFlow.backInterceptedLabel'),
      text: intercepted,
      lines: both ? LINES.interception : LINES.single,
    })
  }
  return words
}

async function printSheet(
  printWindow: Window, url: string, parts: readonly BandPart[], known: PrintKnown,
): Promise<void> {
  const doc = printWindow.document
  const locale = i18n.global.locale.value
  doc.documentElement.lang = locale
  doc.documentElement.dir = getLanguageDir(locale)
  const style = doc.createElement('style')
  style.textContent = SHEET + platformFaces()
  doc.head.appendChild(style)
  doc.body.style.fontFamily = getComputedStyle(document.documentElement).getPropertyValue('--font-sans')
  const page = doc.createElement('main')
  page.className = 'sheet'
  const picture = doc.createElement('img')
  picture.className = 'picture'
  // Its size comes with the words, which decide how high it may stand.
  picture.style.visibility = 'hidden'
  page.appendChild(picture)
  doc.body.appendChild(page)

  const there = settled(picture, url)
  const [sheet, sign] = await Promise.all([
    runSheet(url, known.runId, known.kind),
    signWish() ? signOnPaper(url) : null,
  ])
  const words = wordsOf(sheet, parts)
  const band = await drawBand(await bandLines(sheet, parts), sign)
  if (!(await there)) return
  const tallest = words.length ? TALLEST.withWords : TALLEST.alone
  const shape = picture.naturalHeight / picture.naturalWidth || 1
  const height = Math.min(tallest, BAND_WIDTH * shape)
  picture.style.height = `${height}mm`
  picture.style.width = `${height / shape}mm`
  picture.style.visibility = ''

  if (band) {
    const strip = doc.createElement('img')
    strip.className = 'band'
    page.appendChild(strip)
    await settled(strip, band.url)
  }
  if (words.length) {
    const box = doc.createElement('section')
    box.className = 'words'
    for (const { label, text, lines } of words) {
      const head = doc.createElement('h2')
      head.textContent = label.toLocaleUpperCase(locale)
      const said = doc.createElement('p')
      said.dir = 'auto'
      said.style.setProperty('-webkit-line-clamp', String(lines))
      // One paragraph: a blank line in it would take the place of a line.
      said.textContent = text.replace(/\s+/g, ' ')
      box.append(head, said)
    }
    page.appendChild(box)
    // Laid out once, so that the typeface is asked for before it is waited for.
    void page.offsetHeight
    await doc.fonts?.ready
  }
  printWindow.print()
}

/** Whether the picture under this address arrived. */
function settled(picture: HTMLImageElement, src: string): Promise<boolean> {
  return new Promise((resolve) => {
    picture.onload = () => resolve(true)
    picture.onerror = () => resolve(false)
    picture.src = src
  })
}

/** The platform's own typeface for the new document, which has none of the
 *  page's style sheets. */
function platformFaces(): string {
  const rules: string[] = []
  for (const sheet of Array.from(document.styleSheets)) {
    let list: CSSRuleList
    try {
      list = sheet.cssRules
    } catch {
      continue // a sheet of another host does not let itself be read
    }
    for (const rule of Array.from(list)) {
      if (!rule.cssText.startsWith('@font-face')) continue
      rules.push(rule.cssText.replace(/url\("([^"]+)"\)/g, (whole, at: string) => {
        try {
          return `url("${new URL(at, sheet.href || document.baseURI).href}")`
        } catch {
          return whole
        }
      }))
    }
  }
  return rules.join('\n')
}
