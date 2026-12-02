// Browser half of devserver/tests/test_browser_seminar_resilience.py (UCD-615 Stage 0).
//
// Drives the system Chromium through the Playwright that the frontend already
// has in its node_modules: nothing is installed and no browser is downloaded.
// It opens the model comparison of the built frontend, which the pytest side
// serves together with a mocked API, starts one comparison and reports what
// the page and the mock server showed, as ONE line of JSON on stdout. The
// verdict belongs to pytest; this script only measures.
//
//   node browser_seminar_resilience.mjs <frontendDir> <baseUrl> <scenario> <chromium>
//
// scenario "image":  samples every card of the comparison every 100 ms until
//                    every card shows a decoded picture or the deadline passes.
// scenario "orphan": waits until the mock server holds the three generation
//                    streams open, then leaves the page by a router navigation
//                    (an SPA unmount, not a reload) and polls how many of the
//                    three the server still holds; then, as a control, leaves
//                    the document and polls again.
//
// Any failure of the procedure itself (selector missing, page not reached)
// exits with status 1 and the cause on stderr, so pytest never takes a broken
// harness for the bug it is meant to reproduce.

import { createRequire } from 'module'

const [frontendDir, baseUrl, scenario, chromiumPath] = process.argv.slice(2)
const PROMPT = 'a lighthouse in fog'
const IMAGE_DEADLINE_MS = 8000
const STREAMS_EXPECTED = 3
const STREAMS_OPEN_DEADLINE_MS = 10000
const UNMOUNT_GRACE_MS = 4000
// The script ends itself before pytest has to kill it, so Chromium is closed
// by Playwright and not left behind.
const OWN_DEADLINE_MS = 40000

const require = createRequire(frontendDir + '/package.json')
const { chromium } = require('playwright')

let browser = null
const fail = async (why) => {
  process.stderr.write(String(why && why.stack ? why.stack : why) + '\n')
  if (browser) await browser.close().catch(() => {})
  process.exit(1)
}
const watchdog = setTimeout(() => fail(`own deadline of ${OWN_DEADLINE_MS} ms passed`), OWN_DEADLINE_MS)

const streams = async () => (await fetch(baseUrl + '/__harness/streams')).json()

async function startComparison(page) {
  await page.goto(baseUrl + '/latent-lab/model-comparison', { waitUntil: 'load', timeout: 15000 })
  await page.locator('[role=textbox]').first().click({ timeout: 10000 })
  await page.keyboard.type(PROMPT)
  await page.locator('button.fl-run[title="Compare All"]:not([disabled])').click({ timeout: 10000 })
}

// One sample per card: [card height in px, naturalWidth of the picture, failure line].
const sampleCards = (page) => page.evaluate(() =>
  [...document.querySelectorAll('.mc-model')].map((model) => {
    const card = model.querySelector('.mgc-card')
    const img = model.querySelector('img.output-image')
    const failure = model.querySelector('.image-failure')
    return [
      card ? card.getBoundingClientRect().height : null,
      img ? img.naturalWidth : null,
      failure ? failure.textContent.trim() : null,
    ]
  }))

async function image(page) {
  await startComparison(page)
  const t0 = Date.now()
  const samples = []
  for (;;) {
    const cards = await sampleCards(page)
    samples.push([Date.now() - t0, cards])
    const recovered = cards.length > 0 && cards.every(([h, w, f]) => h !== null && w > 0 && f === null)
    if (recovered || Date.now() - t0 > IMAGE_DEADLINE_MS) break
    await page.waitForTimeout(100)
  }
  return { samples }
}

async function orphan(page) {
  await startComparison(page)
  const t0 = Date.now()
  let before = await streams()
  while (before.open < STREAMS_EXPECTED && Date.now() - t0 < STREAMS_OPEN_DEADLINE_MS) {
    await page.waitForTimeout(100)
    before = await streams()
  }
  if (before.open !== STREAMS_EXPECTED) {
    throw new Error(`the comparison never held ${STREAMS_EXPECTED} generation streams open: ${JSON.stringify(before)}`)
  }
  // Leaving the instrument the way a link does: the router replaces the view
  // and the comparison unmounts; the document, and with it every connection
  // the page still holds, stays.
  await page.evaluate(() => document.querySelector('#app').__vue_app__.config.globalProperties.$router.push('/impressum'))
  await page.waitForFunction(() => location.pathname === '/impressum', null, { timeout: 5000 })
  await page.waitForFunction(() => document.querySelectorAll('.mc-model').length === 0, null, { timeout: 5000 })
  const t1 = Date.now()
  const timeline = []
  let after = await streams()
  timeline.push([0, after.open])
  while (after.open > 0 && Date.now() - t1 < UNMOUNT_GRACE_MS) {
    await page.waitForTimeout(250)
    after = await streams()
    timeline.push([Date.now() - t1, after.open])
  }
  const path = await page.evaluate(() => location.pathname)
  // Control: leaving the DOCUMENT drops every connection the page holds. If
  // the server does not count these down, it cannot see a closed stream at
  // all, and the measurement above says nothing.
  await page.goto('about:blank')
  const t2 = Date.now()
  let control = await streams()
  while (control.open > 0 && Date.now() - t2 < UNMOUNT_GRACE_MS) {
    await page.waitForTimeout(250)
    control = await streams()
  }
  return { before, after, timeline, path, control }
}

try {
  browser = await chromium.launch({ executablePath: chromiumPath, headless: true })
  const context = await browser.newContext({ viewport: { width: 1600, height: 1000 } })
  await context.addInitScript(() => localStorage.setItem('ai4artsed_language', 'en'))
  const page = await context.newPage()
  const run = { image, orphan }[scenario]
  if (!run) throw new Error(`unknown scenario ${scenario}`)
  const result = await run(page)
  await browser.close()
  clearTimeout(watchdog)
  process.stdout.write(JSON.stringify(result) + '\n')
} catch (err) {
  await fail(err)
}
