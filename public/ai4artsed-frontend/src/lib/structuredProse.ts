/**
 * XSS-safe structured prose parser for library summaries, excerpts, teaching
 * scenarios, memos and plan descriptions on Together.
 *
 * Converts lightweight authored/indexed Markdown conventions (`**bold**`,
 * `*italic*`, `` `code` ``, `_(note)_`, `### subhead`, `- bullet` and `1. / a.`
 * ordered lists, paragraph breaks) into typed AST nodes rendered via plain Vue
 * template elements — never `v-html`.
 *
 * `*italic*` uses the same inner-neighbour rule as `components/EmphasisText.vue`
 * so literal prompt placeholders such as „*“ or „a person feeling *“ stay
 * untouched.
 */

export interface InlineRun {
  text: string
  strong?: boolean
  em?: boolean
  code?: boolean
  muted?: boolean
}

export type ProseBlock =
  | { type: 'p'; runs: InlineRun[] }
  | { type: 'subhead'; runs: InlineRun[] }
  | { type: 'ul'; items: InlineRun[][] }
  | { type: 'ol'; items: Array<{ marker: string; runs: InlineRun[] }> }

export interface TextWithLinksPart {
  text: string
  href?: string
}

const INNER = '[^\\s*„“”"‚‘’\'«»‹›]'
const INLINE_TOKEN_RE = new RegExp(
  [
    '_\\(([^)\\n]+)\\)_',
    '\\*\\*([^\\n]+?)\\*\\*(?!\\*)',
    `\\*(${INNER}(?:[^*\\n]*?${INNER})?)\\*`,
    '`([^`\\n]+?)`',
  ].join('|'),
  'g',
)

const HEADING_LINE_RE = /^#{1,6}\s+(.*\S)\s*$/
const BULLET_LINE_RE = /^[-•]\s+(.*\S)\s*$/
const ORDERED_LINE_RE = /^((?:\d+|[a-z]|[ivxlcdm]+)[.)])\s+(.*\S)\s*$/i
const HTML_COMMENT_RE = /<!--[\s\S]*?-->/g
const URL_IN_TEXT_RE = /https?:\/\/[^\s,;)"'<>]+/g

export function parseInlineRuns(raw: string | null | undefined): InlineRun[] {
  const src = String(raw ?? '')
  if (!src) return []
  const out: InlineRun[] = []
  let last = 0
  for (const m of src.matchAll(INLINE_TOKEN_RE)) {
    const at = m.index ?? 0
    if (at > last) out.push({ text: src.slice(last, at) })
    if (m[1] !== undefined) {
      out.push({ text: `(${m[1]})`, em: true, muted: true })
    } else if (m[2] !== undefined) {
      // Allow single-asterisk emphasis inside bold spans
      const inner = parseInlineRuns(m[2])
      for (const r of inner) out.push({ ...r, strong: true })
    } else if (m[3] !== undefined) {
      out.push({ text: m[3], em: true })
    } else if (m[4] !== undefined) {
      out.push({ text: m[4], code: true })
    }
    last = at + m[0].length
  }
  if (last < src.length || !out.length) {
    out.push({ text: src.slice(last) })
  }
  return out
}

export function parseStructuredProse(raw: string | null | undefined): ProseBlock[] {
  const cleaned = String(raw ?? '')
    .replace(HTML_COMMENT_RE, '')
    .replace(/\r\n/g, '\n')
    .replace(/\r/g, '\n')
    .trim()
  if (!cleaned) return []

  const blocks: ProseBlock[] = []
  let paraLines: string[] = []
  let ulItems: InlineRun[][] = []
  let olItems: Array<{ marker: string; runs: InlineRun[] }> = []

  const flushPara = () => {
    if (!paraLines.length) return
    blocks.push({ type: 'p', runs: parseInlineRuns(paraLines.join('\n')) })
    paraLines = []
  }
  const flushUl = () => {
    if (!ulItems.length) return
    blocks.push({ type: 'ul', items: ulItems })
    ulItems = []
  }
  const flushOl = () => {
    if (!olItems.length) return
    blocks.push({ type: 'ol', items: olItems })
    olItems = []
  }
  const flushAll = () => {
    flushPara()
    flushUl()
    flushOl()
  }

  for (const rawLine of cleaned.split('\n')) {
    const line = rawLine.trim()
    if (!line) {
      flushAll()
      continue
    }
    const hm = line.match(HEADING_LINE_RE)
    if (hm) {
      flushAll()
      blocks.push({ type: 'subhead', runs: parseInlineRuns(hm[1] ?? '') })
      continue
    }
    const bm = line.match(BULLET_LINE_RE)
    if (bm) {
      flushPara()
      flushOl()
      ulItems.push(parseInlineRuns(bm[1] ?? ''))
      continue
    }
    const om = line.match(ORDERED_LINE_RE)
    if (om) {
      flushPara()
      flushUl()
      olItems.push({
        marker: om[1] ?? '1.',
        runs: parseInlineRuns(om[2] ?? ''),
      })
      continue
    }
    flushUl()
    flushOl()
    paraLines.push(line)
  }
  flushAll()
  return blocks
}

export function splitTextWithUrls(raw: string | null | undefined): TextWithLinksPart[] {
  const src = String(raw ?? '')
  if (!src) return []
  const out: TextWithLinksPart[] = []
  let last = 0
  for (const m of src.matchAll(URL_IN_TEXT_RE)) {
    const at = m.index ?? 0
    let url = m[0]
    let trailing = ''
    while (/[.]$/.test(url)) {
      trailing = url.slice(-1) + trailing
      url = url.slice(0, -1)
    }
    if (at > last) out.push({ text: src.slice(last, at) })
    out.push({ text: url, href: url })
    if (trailing) out.push({ text: trailing })
    last = at + m[0].length
  }
  if (last < src.length || !out.length) {
    out.push({ text: src.slice(last) })
  }
  return out
}
