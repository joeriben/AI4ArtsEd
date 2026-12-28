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

// Every context signs in as a place of its own: the stage one viewport keeps
// on the mocked server does not reach the next (LayoutFrontend).
const newPlace = () => fetch(`${baseUrl}/api/__test__/new-place`, { method: 'POST' })

async function newPage(locale, [width, height]) {
  const context = await browser.newContext({ viewport: { width, height } })
  // On a page not seen before, help opens its window over it by itself.
  const seen = ['/together', ...(spec.instruments ?? []).map((slug) => `/latent-lab/${slug}`)]
  await context.addInitScript(([lang, pages]) => {
    localStorage.setItem('ai4artsed_language', lang)
    localStorage.setItem('ai4artsed_page_address_seen', JSON.stringify(pages))
  }, [locale, seen])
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
  const cornersEl = document.querySelector('.empty-stage-corners')
  const plusEl = document.querySelector('.center-column .fixture-plus')
  const gearEl = document.querySelector('.center-column .fixture-gear')
  const splitterEl = document.querySelector('.stage-splitter')
  const speechEl = document.querySelector('.speech-zone')
  const writeEl = document.querySelector('.turn-writing')
  const footerEl = document.querySelector('.footer-gallery')
  return {
    innerWidth,
    innerHeight,
    cols,
    table: shown(tableEl) ? box(tableEl.getBoundingClientRect()) : null,
    emptyCornersShown: shown(cornersEl),
    plusShown: shown(plusEl),
    gearShown: shown(gearEl),
    splitterShown: shown(splitterEl),
    speech: shown(speechEl) ? box(speechEl.getBoundingClientRect()) : null,
    write: shown(writeEl) ? box(writeEl.getBoundingClientRect()) : null,
    footer: shown(footerEl) ? box(footerEl.getBoundingClientRect()) : null,
  }
}

async function together() {
  const measurements = []
  for (const viewport of spec.viewports) {
    await newPlace()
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

function measureReplayState() {
  const box = (r) => ({ left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height })
  const shown = (el) => !!el && getComputedStyle(el).display !== 'none' && el.getBoundingClientRect().height > 0
  const centerEl = document.querySelector('section.cmp-column.center-column')
  const tableEl = document.querySelector('.together-table.stage-shell')
  const deckEl = document.querySelector('.stage-deck')
  const turnEl = document.querySelector('.resona-voice.flow .turn')
  const userEl = document.querySelector('.sheet-head .sheet-user-words')
  const liftEl = document.querySelector('.sheet-head .lift-btn')
  const speakEl = document.querySelector('.sheet-head .speak-btn')
  const scrollerEl = document.querySelector('.sheet-scroller')
  const railEl = document.querySelector('.sheet-scroll-rail')
  const writeEl = document.querySelector('.turn-writing')
  const sents = [...document.querySelectorAll('.sent-stack .voice-sent')]
  const lastSent = sents.length ? sents[sents.length - 1] : null
  const planSteps = [...document.querySelectorAll('.stage-deck .plan-node .plan-steps.show-only li')]
  return {
    innerWidth,
    innerHeight,
    center: shown(centerEl) ? { ...box(centerEl.getBoundingClientRect()), scrollTop: centerEl.scrollTop } : null,
    table: shown(tableEl) ? box(tableEl.getBoundingClientRect()) : null,
    deck: shown(deckEl) ? {
      ...box(deckEl.getBoundingClientRect()),
      scrollHeight: deckEl.scrollHeight,
      clientHeight: deckEl.clientHeight,
    } : null,
    splitterCount: document.querySelectorAll('.stage-splitter').length,
    exchangeGridCount: document.querySelectorAll('.exchange-grid').length,
    roleTagCount: document.querySelectorAll('.turn-role-tag').length,
    turn: shown(turnEl) ? box(turnEl.getBoundingClientRect()) : null,
    userWords: shown(userEl) ? box(userEl.getBoundingClientRect()) : null,
    liftBtn: shown(liftEl) ? box(liftEl.getBoundingClientRect()) : null,
    speakBtn: shown(speakEl) ? box(speakEl.getBoundingClientRect()) : null,
    scroller: shown(scrollerEl) ? {
      ...box(scrollerEl.getBoundingClientRect()),
      scrollHeight: scrollerEl.scrollHeight,
      clientHeight: scrollerEl.clientHeight,
      scrollTop: scrollerEl.scrollTop,
    } : null,
    railShown: shown(railEl),
    write: shown(writeEl) ? box(writeEl.getBoundingClientRect()) : null,
    lastSentText: lastSent ? lastSent.textContent.trim() : '',
    lastSentRect: lastSent && shown(lastSent) ? box(lastSent.getBoundingClientRect()) : null,
    planStepCount: planSteps.length,
    planStepsVisibleInDeck: deckEl ? planSteps.every((li) => {
      const lr = li.getBoundingClientRect()
      const dr = deckEl.getBoundingClientRect()
      return lr.height > 0 && lr.top >= dr.top - 1 && lr.bottom <= dr.bottom + 2
    }) : false,
  }
}

async function together_replay() {
  const measurements = []
  for (const c of spec.cases) {
    for (const viewport of spec.viewports) {
      await newPlace()
      const context = await browser.newContext({ viewport: { width: viewport[0], height: viewport[1] } })
      await context.addInitScript((init) => {
        if (sessionStorage.getItem('__together_replay_seeded__') === '1') return
        sessionStorage.setItem('__together_replay_seeded__', '1')
        localStorage.setItem('ai4artsed_language', init.locale)
        localStorage.setItem('ai4artsed_page_address_seen', JSON.stringify(['/together']))
        localStorage.setItem('browser_id', init.browserId)
        const computedDeviceId = `${init.browserId}_${new Date().toISOString().split('T')[0]}`
        localStorage.setItem('resona_active_journal', init.journalId)
        if (init.board) {
          // The stage as this browser kept it before 2026-12-08, for the
          // conversation it had open; the page hands it to the server once.
          localStorage.setItem('resona_board', JSON.stringify({
            version: 4,
            deviceId: computedDeviceId,
            browserId: init.browserId,
            journalId: init.journalId,
            savedAt: Date.now(),
            board: init.board,
          }))
        } else {
          localStorage.removeItem('resona_board')
        }
      }, {
        locale: spec.locale,
        browserId: c.browserId,
        journalId: c.journalId,
        board: c.board || null,
      })
      const page = await context.newPage()
      await page.goto(`${baseUrl}/together`, { waitUntil: 'load', timeout: PAGE_TIMEOUT_MS })
      await page.locator('.sent-stack .voice-sent').first().waitFor({ state: 'visible', timeout: PAGE_TIMEOUT_MS })
      await page.evaluate(async () => { await document.fonts.ready })
      const initial = await settled(page, measureReplayState)

      // Scroll sheet to bottom and verify last sentence is 100% unclipped
      await page.evaluate(() => {
        const sc = document.querySelector('.sheet-scroller')
        if (sc) sc.scrollTop = sc.scrollHeight
      })
      const atBottom = await settled(page, measureReplayState)

      // Expand/collapse user question if requested
      let userExpandedHeight = null
      if (c.checkUserExpand) {
        await page.locator('.sheet-head .sheet-user-words').click({ timeout: PAGE_TIMEOUT_MS })
        const exp = await settled(page, measureReplayState)
        userExpandedHeight = exp.userWords ? exp.userWords.height : null
        await page.locator('.sheet-head .sheet-user-words').click({ timeout: PAGE_TIMEOUT_MS })
        await settled(page, measureReplayState)
      }

      // Direct-writing keystroke -> focusCompose({ preventScroll: true }) must keep centerColumn.scrollTop === 0
      await page.keyboard.press('w')
      await page.waitForTimeout(80)
      const afterFocus = await page.evaluate(() => {
        const col = document.querySelector('section.cmp-column.center-column')
        const inp = document.querySelector('textarea.write-line')
        return {
          centerScrollTop: col ? col.scrollTop : -1,
          typedValue: inp ? inp.value : '',
        }
      })

      // Clear typed character so write line returns to empty state before held-card check
      await page.evaluate(() => {
        const inp = document.querySelector('textarea.write-line')
        if (inp) {
          inp.value = ''
          inp.dispatchEvent(new Event('input', { bubbles: true }))
          inp.blur()
        }
      })

      let held = null
      if (c.checkHeldPlan) {
        await page.locator('.stage-deck .plan-node').click({ timeout: PAGE_TIMEOUT_MS })
        await page.locator('.held-stage-backdrop .held-card.plan-node').waitFor({ state: 'visible', timeout: PAGE_TIMEOUT_MS })
        const openHeld = await page.evaluate(() => {
          const box = (r) => ({ left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height })
          const shown = (el) => !!el && getComputedStyle(el).display !== 'none' && el.getBoundingClientRect().height > 0
          const heldEl = document.querySelector('.held-stage-backdrop .held-card.plan-node')
          const writeEl = document.querySelector('.turn-writing')
          const stepEls = [...document.querySelectorAll('.held-card .plan-object.held-full .plan-steps li')]
          const headEls = [...document.querySelectorAll('.held-card .plan-object.held-full .phase-head')]
          const btns = [...document.querySelectorAll('.held-card .plan-copy-btn')].map(b => b.textContent.trim())
          return {
            heldShown: shown(heldEl),
            heldRect: heldEl ? box(heldEl.getBoundingClientRect()) : null,
            writeShown: shown(writeEl),
            writeRect: writeEl ? box(writeEl.getBoundingClientRect()) : null,
            fullStepCount: stepEls.length,
            phaseHeadCount: headEls.length,
            actionLabels: btns,
          }
        })
        await page.keyboard.press('Escape')
        await page.locator('.stage-deck .plan-node').waitFor({ state: 'visible', timeout: PAGE_TIMEOUT_MS })
        const afterEscape = await page.evaluate(() => ({
          heldCount: document.querySelectorAll('.held-card').length,
          stagePlanCount: document.querySelectorAll('.stage-deck .plan-node').length,
        }))

        // Open again and click backdrop outside .held-card (near top-left of backdrop)
        await page.locator('.stage-deck .plan-node').click({ timeout: PAGE_TIMEOUT_MS })
        await page.locator('.held-stage-backdrop .held-card.plan-node').waitFor({ state: 'visible', timeout: PAGE_TIMEOUT_MS })
        const backdropBox = await page.locator('.held-stage-backdrop').boundingBox()
        if (backdropBox) {
          await page.mouse.click(backdropBox.x + 6, backdropBox.y + 6)
        }
        await page.locator('.stage-deck .plan-node').waitFor({ state: 'visible', timeout: PAGE_TIMEOUT_MS })
        const afterBackdropClick = await page.evaluate(() => ({
          heldCount: document.querySelectorAll('.held-card').length,
          stagePlanCount: document.querySelectorAll('.stage-deck .plan-node').length,
        }))

        // Click Jalhed & Rylander library entry in Agent-Regal -> opens full unclipped dossier in focus
        const jalhedLocator = page.locator('.agent-shelf .ag-item', { hasText: 'World 3 revisited' })
        await jalhedLocator.click({ timeout: PAGE_TIMEOUT_MS })
        await page.locator('.held-stage-backdrop .held-card.entity-node .ec-doc-sec').first().waitFor({ state: 'visible', timeout: PAGE_TIMEOUT_MS })
        const libOpen = await page.evaluate(() => {
          const box = (r) => ({ left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height })
          const shown = (el) => !!el && getComputedStyle(el).display !== 'none' && el.getBoundingClientRect().height > 0
          const heldEl = document.querySelector('.held-stage-backdrop .held-card.entity-node')
          const frontEl = heldEl ? heldEl.querySelector('.face:not(.back)') : null
          const writeEl = document.querySelector('.turn-writing')
          const txt = frontEl ? frontEl.textContent || '' : ''
          return {
            shown: shown(heldEl),
            heldRect: heldEl ? box(heldEl.getBoundingClientRect()) : null,
            writeRect: writeEl ? box(writeEl.getBoundingClientRect()) : null,
            hasUnclippedEnd: txt.includes('exposing and problematising'),
            hasCriteria: txt.includes('The Four Sequential Criteria'),
            hasRawAsterisk: txt.includes('*solutions*'),
          }
        })
        await page.locator('.held-card.entity-node .face:not(.back) .asm-del').click({ timeout: PAGE_TIMEOUT_MS })
        await page.locator('.stage-deck .plan-node').waitFor({ state: 'visible', timeout: PAGE_TIMEOUT_MS })
        const libAfterClose = await page.evaluate(() => ({
          afterCloseHeldCount: document.querySelectorAll('.held-card').length,
          afterCloseAgentCount: document.querySelectorAll('.agent-shelf .ag-item').length,
        }))

        // Move Jalhed & Rylander into Eigenes Regal and verify real browser Page Reload (0ms immediate + cross-UTC-day)
        await jalhedLocator.locator('.hist-keep').click({ timeout: PAGE_TIMEOUT_MS })
        await page.reload({ waitUntil: 'load', timeout: PAGE_TIMEOUT_MS })
        await page.locator('.sent-stack .voice-sent').first().waitFor({ state: 'visible', timeout: PAGE_TIMEOUT_MS })
        const afterImmediateReload = await page.evaluate(() => ({
          userShelfCount: document.querySelectorAll('.user-shelf .shelf-card').length,
          agentShelfCount: document.querySelectorAll('.agent-shelf .ag-item').length,
          stagePlanCount: document.querySelectorAll('.stage-deck .plan-node').length,
        }))

        // Nothing kept on this device (another device of the place, or this
        // one on another day): the conversation and its stage come from the
        // server (2026-12-08).
        await page.evaluate(() => {
          localStorage.removeItem('resona_board')
          localStorage.removeItem('resona_active_journal')
        })
        await page.reload({ waitUntil: 'load', timeout: PAGE_TIMEOUT_MS })
        await page.locator('.sent-stack .voice-sent').first().waitFor({ state: 'visible', timeout: PAGE_TIMEOUT_MS })
        await page.locator('.stage-deck .plan-node').waitFor({ state: 'visible', timeout: PAGE_TIMEOUT_MS })
        const afterReloadWithoutCopy = await page.evaluate(() => ({
          userShelfCount: document.querySelectorAll('.user-shelf .shelf-card').length,
          agentShelfCount: document.querySelectorAll('.agent-shelf .ag-item').length,
          stagePlanCount: document.querySelectorAll('.stage-deck .plan-node').length,
        }))

        held = {
          openHeld,
          afterEscape,
          afterBackdropClick,
          libraryFocus: { ...libOpen, ...libAfterClose },
          reloadCheck: { afterImmediateReload, afterReloadWithoutCopy },
        }
      }

      measurements.push({
        caseId: c.id,
        viewport,
        initial,
        atBottom,
        userExpandedHeight,
        afterFocus,
        held,
      })
      await context.close()
    }
  }
  return { measurements }
}

try {
  browser = await chromium.launch({ executablePath: chromiumPath, headless: true })
  const run = { header, columns, together, together_replay }[scenario]
  if (!run) throw new Error(`unknown scenario ${scenario}`)
  const result = await run()
  await browser.close()
  clearTimeout(watchdog)
  process.stdout.write(JSON.stringify(result) + '\n')
} catch (err) {
  await fail(err)
}
