// Browser half of devserver/tests/test_browser_ui_layout_invariants.py.
//
// Drives the system Chromium through the Playwright that the frontend already
// has in its node_modules: nothing is installed and no browser is downloaded.
// The pytest side serves the built frontend together with a mocked API; this
// script opens pages of it, measures boxes and reports them as ONE line of
// JSON on stdout. The verdict belongs to pytest; this script only measures.
//
//   node browser_ui_layout_invariants.mjs <frontendDir> <baseUrl> <scenario> <chromium> <spec>
//
// <spec> is a JSON object; its `deadlineMs` is the script's own deadline.
//
// scenario "header":  for every language of spec.locales a fresh context opens
//                     spec.path in that language. Once the policy panel shows
//                     the queue, the energy cells and the filter level, the
//                     window is set to each size of spec.viewports and then to
//                     spec.hiddenAt, and measured: the panel, the extent of
//                     what each of the header's three groups shows, the window
//                     and the width of the page.
// scenario "columns": for every size of spec.viewports and every instrument of
//                     spec.instruments, opens /latent-lab/<instrument> in
//                     spec.locale. Where the preparing column holds a model
//                     picker, its chip number spec.lineupChip is chosen and
//                     the box at the foot of the column is given time to name
//                     spec.lineupSize models. Then it measures the column, the
//                     drawer of runs under it where the page shows one, and
//                     the favourites strip.
//
// Any failure of the procedure itself (selector missing, page not reached,
// layout not settling) exits with status 1 and the cause on stderr, so pytest
// never takes a broken harness for a finding.

import { createRequire } from 'module'

const [frontendDir, baseUrl, scenario, chromiumPath, specJson] = process.argv.slice(2)
const spec = JSON.parse(specJson)
// The script ends itself before pytest has to kill it, so Chromium is closed
// by Playwright and not left behind.
const OWN_DEADLINE_MS = spec.deadlineMs
const PAGE_TIMEOUT_MS = 15000
const NOTE_TIMEOUT_MS = 10000
const SETTLE_TRIES = 30

const require = createRequire(frontendDir + '/package.json')
const { chromium } = require('playwright')

let browser = null
const fail = async (why) => {
  process.stderr.write(String(why && why.stack ? why.stack : why) + '\n')
  if (browser) await browser.close().catch(() => {})
  process.exit(1)
}
const watchdog = setTimeout(() => fail(`own deadline of ${OWN_DEADLINE_MS} ms passed`), OWN_DEADLINE_MS)

async function newPage(locale, [width, height]) {
  const context = await browser.newContext({ viewport: { width, height } })
  await context.addInitScript((lang) => localStorage.setItem('ai4artsed_language', lang), locale)
  return { context, page: await context.newPage() }
}

/** The measurement once two in a row, taken a frame and 100 ms apart, agree. */
async function settled(page, measure, arg) {
  let last = null
  for (let i = 0; i < SETTLE_TRIES; i++) {
    await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))))
    const now = JSON.stringify(await page.evaluate(measure, arg))
    if (now === last) return JSON.parse(now)
    last = now
    await page.waitForTimeout(100)
  }
  throw new Error(`the layout did not settle within ${SETTLE_TRIES} measurements; last: ${last}`)
}

// Runs in the page. The header's three groups, the policy panel, the window.
function measureHeader() {
  const box = (r) => ({ left: r.left, right: r.right, top: r.top, bottom: r.bottom })
  const clipped = (r, clip) => clip
    ? { left: Math.max(r.left, clip.left), right: Math.min(r.right, clip.right),
        top: Math.max(r.top, clip.top), bottom: Math.min(r.bottom, clip.bottom) }
    : r
  // What a group shows: the union of the boxes of everything rendered inside
  // it, each cut to the ancestors that clip their overflow. A group's own box
  // is its grid track and says nothing about its content; what is laid over
  // the row (a menu, a tooltip) or not displayed is left out.
  const extent = (root) => {
    let union = null
    const walk = (el, clip) => {
      const cs = getComputedStyle(el)
      if (cs.display === 'none' || cs.position === 'absolute' || cs.position === 'fixed') return
      const r = box(el.getBoundingClientRect())
      const seen = clipped(r, clip)
      if (cs.visibility !== 'hidden' && seen.right > seen.left && seen.bottom > seen.top) {
        union = union
          ? { left: Math.min(union.left, seen.left), right: Math.max(union.right, seen.right),
              top: Math.min(union.top, seen.top), bottom: Math.max(union.bottom, seen.bottom) }
          : seen
      }
      const clips = cs.overflowX !== 'visible' || cs.overflowY !== 'visible'
      for (const child of el.children) walk(child, clips ? clipped(r, clip) : clip)
    }
    for (const child of root.children) walk(child, null)
    return union
  }
  const panelEl = document.querySelector('.policy-panel')
  const panelShown = !!panelEl && getComputedStyle(panelEl).display !== 'none' && panelEl.getClientRects().length > 0
  const cells = panelShown ? [...panelEl.children] : []
  return {
    lang: document.documentElement.getAttribute('lang'),
    dir: getComputedStyle(document.documentElement).direction,
    innerWidth,
    scrollWidth: document.documentElement.scrollWidth,
    panel: panelShown
      ? { shown: true, ...box(panelEl.getBoundingClientRect()),
          cells: cells.filter((c) => !c.classList.contains('cell-empty')).length,
          texts: cells.map((c) => c.textContent.trim()) }
      : { shown: false },
    left: extent(document.querySelector('.header-left')),
    selector: box(document.querySelector('.mode-selector').getBoundingClientRect()),
    nav: extent(document.querySelector('.header-nav-links')),
  }
}

async function header() {
  const measurements = []
  for (const locale of spec.locales) {
    const { context, page } = await newPage(locale, spec.viewports[0])
    await page.goto(baseUrl + spec.path, { waitUntil: 'load', timeout: PAGE_TIMEOUT_MS })
    // The panel with the queue column and the energy cells, and the filter
    // cell past its dash: the level has been read.
    await page.waitForFunction(() => {
      const panel = document.querySelector('.policy-panel.has-energy.has-queue')
      if (!panel || !document.querySelector('.mode-selector')) return false
      const last = panel.lastElementChild
      return !!last && last.textContent.trim() !== '' && last.textContent.trim() !== '—'
    }, null, { timeout: PAGE_TIMEOUT_MS })
    await page.evaluate(async () => { await document.fonts.ready })
    for (const viewport of [...spec.viewports, spec.hiddenAt]) {
      await page.setViewportSize({ width: viewport[0], height: viewport[1] })
      measurements.push({ locale, viewport, ...(await settled(page, measureHeader)) })
    }
    await context.close()
  }
  return { measurements }
}

// Runs in the page. The preparing column, and what stands under it.
function measureColumn() {
  const box = (r) => ({ left: r.left, right: r.right, top: r.top, bottom: r.bottom })
  const shown = (el) => !!el && getComputedStyle(el).display !== 'none' && el.getBoundingClientRect().height > 0
  const columnEl = document.querySelector('section.cmp-column')
  const column = box(columnEl.getBoundingClientRect())
  // A drawer of runs counts where it stands under the column: across its
  // width and below its top.
  const drawers = [...document.querySelectorAll('.output-drawer')].filter(shown)
    .map((d) => box(d.getBoundingClientRect()))
    .filter((d) => d.right > column.left && d.left < column.right && d.top > column.top)
    .sort((a, b) => a.top - b.top)
  const footerEl = document.querySelector('.footer-gallery')
  return {
    innerHeight,
    column,
    drawer: drawers[0] || null,
    footer: shown(footerEl) ? box(footerEl.getBoundingClientRect()) : null,
    noteModels: columnEl.querySelectorAll('.smn-item').length,
  }
}

async function columns() {
  const measurements = []
  for (const viewport of spec.viewports) {
    const { context, page } = await newPage(spec.locale, viewport)
    for (const slug of spec.instruments) {
      await page.goto(`${baseUrl}/latent-lab/${slug}`, { waitUntil: 'load', timeout: PAGE_TIMEOUT_MS })
      await page.locator('section.cmp-column').first().waitFor({ state: 'visible', timeout: PAGE_TIMEOUT_MS })
      const picker = page.locator('section.cmp-column .model-picker')
      if (await picker.count()) {
        // The picker sets its first lineup once it has read the rows; a choice
        // made before that would be taken back by it.
        await picker.locator('.picker-member').first().waitFor({ state: 'visible', timeout: PAGE_TIMEOUT_MS })
        await picker.locator('button.chip-select-option').nth(spec.lineupChip).click({ timeout: PAGE_TIMEOUT_MS })
        await page.waitForFunction((n) => document.querySelectorAll('section.cmp-column .picker-member').length === n,
          spec.lineupSize, { timeout: PAGE_TIMEOUT_MS })
        // The box at the foot names the models once their profiles are read;
        // where it does not, the count says so and pytest decides.
        await page.waitForFunction((n) => document.querySelectorAll('section.cmp-column .smn-item').length === n,
          spec.lineupSize, { timeout: NOTE_TIMEOUT_MS }).catch(() => {})
      }
      await page.evaluate(async () => { await document.fonts.ready })
      measurements.push({ slug, viewport, ...(await settled(page, measureColumn)) })
    }
    await context.close()
  }
  return { measurements }
}


function measureTogether() {
  const box = (r) => ({ left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height })
  const shown = (el) => !!el && getComputedStyle(el).display !== 'none' && el.getBoundingClientRect().height > 0
  const cols = [...document.querySelectorAll('section.cmp-column')].filter(shown).map(el => box(el.getBoundingClientRect()))
  const tableEl = document.querySelector('.together-table')
  const speechEl = document.querySelector('.speech-zone')
  const footerEl = document.querySelector('.footer-gallery')
  return {
    innerWidth,
    innerHeight,
    cols,
    table: shown(tableEl) ? box(tableEl.getBoundingClientRect()) : null,
    speech: shown(speechEl) ? box(speechEl.getBoundingClientRect()) : null,
    footer: shown(footerEl) ? box(footerEl.getBoundingClientRect()) : null,
  }
}

async function together() {
  const measurements = []
  for (const viewport of spec.viewports) {
    const { context, page } = await newPage(spec.locale, viewport)
    await page.goto(`${baseUrl}/together`, { waitUntil: 'load', timeout: PAGE_TIMEOUT_MS })
    await page.locator('section.cmp-column').first().waitFor({ state: 'visible', timeout: PAGE_TIMEOUT_MS })
    await page.evaluate(async () => { await document.fonts.ready })
    const open = await settled(page, measureTogether)
    await page.locator('.user-shelf > .col-fold').click({ timeout: PAGE_TIMEOUT_MS })
    await page.locator('.agent-shelf > .col-fold').click({ timeout: PAGE_TIMEOUT_MS })
    const folded = await settled(page, measureTogether)
    measurements.push({ viewport, open, folded })
    await context.close()
  }
  return { measurements }
}

try {
  browser = await chromium.launch({ executablePath: chromiumPath, headless: true })
  const run = { header, columns, together }[scenario]
  if (!run) throw new Error(`unknown scenario ${scenario}`)
  const result = await run()
  await browser.close()
  clearTimeout(watchdog)
  process.stdout.write(JSON.stringify(result) + '\n')
} catch (err) {
  await fail(err)
}
