// Browser half of devserver/tests/test_browser_start_icon_cancel.py.
//
// Drives the system Chromium through the Playwright in the frontend's
// node_modules (nothing installed, no browser downloaded). For every case of
// spec.cases ({slug, viewport, locale}) a fresh context opens
// /latent-lab/<slug>, waits for the trigger in the middle of the shell bar to
// be ready, measures it, presses it, measures the running state and the
// state with the pointer on it, presses it again (the stop), waits for the
// mock server to see the probe's stream closed, and measures once more.
// Reports ONE line of JSON on stdout; the verdict belongs to pytest.
//
//   node browser_start_icon_cancel.mjs <frontendDir> <baseUrl> <chromium> <spec>
//
// A failure of the procedure itself exits with status 1 and the cause on
// stderr, so pytest never takes a broken harness for a finding.

import { createRequire } from 'module'

const [frontendDir, baseUrl, chromiumPath, specJson] = process.argv.slice(2)
const spec = JSON.parse(specJson)
const PAGE_TIMEOUT_MS = 20000

const require = createRequire(frontendDir + '/package.json')
const { chromium } = require('playwright')

let browser = null
const fail = async (why) => {
  process.stderr.write(String(why && why.stack ? why.stack : why) + '\n')
  if (browser) await browser.close().catch(() => {})
  process.exit(1)
}
const watchdog = setTimeout(() => fail(`own deadline of ${spec.deadlineMs} ms passed`), spec.deadlineMs)

const probes = async () => (await fetch(`${baseUrl}/api/__test__/probes`)).json()

// Runs in the page: the trigger, its svg and marks, the bar and its groups.
function measure() {
  const box = (el) => {
    if (!el) return null
    const r = el.getBoundingClientRect()
    return { left: r.left, right: r.right, top: r.top, bottom: r.bottom }
  }
  // The extent of what a group of the bar SHOWS (its children), not the group
  // box, which is flex: 1 and always reaches the middle.
  const content = (group) => {
    if (!group) return null
    const boxes = [...group.querySelectorAll('*')]
      .filter((el) => el.children.length === 0 && el.getClientRects().length)
      .map((el) => el.getBoundingClientRect())
      .filter((r) => r.width > 0 && r.height > 0)
    if (!boxes.length) return null
    return {
      left: Math.min(...boxes.map((r) => r.left)), right: Math.max(...boxes.map((r) => r.right)),
      top: Math.min(...boxes.map((r) => r.top)), bottom: Math.max(...boxes.map((r) => r.bottom)),
    }
  }
  const bar = document.querySelector('.shell-bar')
  const button = document.querySelector('.shell-bar-center button.fl-run')
  const svg = button?.querySelector('svg.play')
  const arc = svg?.querySelector('circle.fl-arc')
  const square = svg?.querySelector('rect.fl-stop')
  let ringInner = null
  if (arc) {
    // The ring's inner edge: r 7.5 minus half the 2-unit stroke, in px.
    const r = arc.getBoundingClientRect()
    const scale = r.width / 17 // the circle's box spans r*2 + stroke = 17 units
    const cx = r.left + r.width / 2
    const cy = r.top + r.height / 2
    const inner = 6.5 * scale
    // The largest axis-aligned square inside the inner circle.
    const half = inner / Math.SQRT2
    ringInner = { left: cx - half, right: cx + half, top: cy - half, bottom: cy + half }
  }
  const fail = [...document.querySelectorAll('.lab-prep-err')]
    .map((el) => el.textContent.trim()).filter(Boolean).join(' | ')
  return {
    window: { left: 0, right: window.innerWidth, top: 0, bottom: window.innerHeight },
    bar: box(bar),
    leftContent: content(document.querySelector('.shell-bar-left')),
    rightContent: content(document.querySelector('.shell-bar-right')),
    button: box(button),
    svg: box(svg),
    progress: box(document.querySelector('.shell-bar-center .lab-prog')),
    triangle: !!svg?.querySelector('path'),
    ring: !!arc,
    square: square ? box(square) : null,
    ringInner,
    running: !!button?.classList.contains('running'),
    disabled: !!button?.disabled,
    label: button?.getAttribute('aria-label') || '',
    title: button?.getAttribute('title') || '',
    failureLine: fail,
  }
}

async function oneCase(c) {
  const [width, height] = c.viewport
  const context = await browser.newContext({ viewport: { width, height } })
  await context.addInitScript((lang) => localStorage.setItem('ai4artsed_language', lang), c.locale)
  await fetch(`${baseUrl}/api/__test__/new-place`, { method: 'POST' })
  const page = await context.newPage()
  page.setDefaultTimeout(PAGE_TIMEOUT_MS)
  await page.goto(`${baseUrl}/latent-lab/${c.slug}`)
  const trigger = page.locator('.shell-bar-center button.fl-run')
  await trigger.waitFor({ state: 'visible' })
  await page.waitForFunction(() => {
    const b = document.querySelector('.shell-bar-center button.fl-run')
    return b && !b.disabled && b.classList.contains('ready')
  })
  const before = (await probes()).closed_by_reader.length
  const opened = (await probes()).opened.length

  const idle = await page.evaluate(measure)

  await trigger.click()
  await page.waitForSelector('.shell-bar-center button.fl-run.running.cancellable rect.fl-stop')
  // The batch is out at the server before the stop is pressed.
  for (let i = 0; i < 100 && (await probes()).opened.length <= opened; i++) await page.waitForTimeout(100)
  // Move the pointer away first so "running" is measured without hover.
  await page.mouse.move(1, height - 1)
  await page.waitForTimeout(150)
  const running = await page.evaluate(measure)

  await trigger.hover()
  await page.waitForTimeout(250)
  const hover = {
    squareOpacity: await page.evaluate(() => {
      const sq = document.querySelector('.shell-bar-center button.fl-run rect.fl-stop')
      return sq ? Number(getComputedStyle(sq).opacity) : 0
    }),
    svg: (await page.evaluate(measure)).svg,
  }

  await trigger.click()
  await page.waitForFunction(() => {
    const b = document.querySelector('.shell-bar-center button.fl-run')
    return b && !b.classList.contains('running')
  })
  let serverSawTheStop = false
  for (let i = 0; i < 50; i++) {
    if ((await probes()).closed_by_reader.length > before) { serverSawTheStop = true; break }
    await page.waitForTimeout(100)
  }
  await page.mouse.move(1, height - 1)
  await page.waitForTimeout(150)
  const stopped = { ...(await page.evaluate(measure)), serverSawTheStop }
  await context.close()
  return { slug: c.slug, viewport: c.viewport, locale: c.locale, idle, running, hover, stopped }
}

// Feature Probing: the first of the two numbered triangles, started, measured
// at rest and under the pointer (or as a touch screen), then stopped.
function numberedState() {
  const b = document.querySelectorAll('.shell-bar-center button.fl-run')[0]
  const sq = b?.querySelector('rect.fl-stop')
  const fig = b?.querySelector('svg.play > text.play-number')
  const fail = [...document.querySelectorAll('.lab-prep-err')]
    .map((el) => el.textContent.trim()).filter(Boolean).join(' | ')
  return {
    running: !!b?.classList.contains('running'),
    disabled: !!b?.disabled,
    ring: !!b?.querySelector('circle.fl-arc'),
    hasSquare: !!sq,
    hasFigure: !!fig,
    squareOpacity: sq ? Number(getComputedStyle(sq).opacity) : 0,
    figureOpacity: fig ? Number(getComputedStyle(fig).opacity) : 0,
    failureLine: fail,
  }
}

async function numberedCase(n) {
  const [width, height] = n.viewport
  const context = await browser.newContext({
    viewport: { width, height }, hasTouch: n.touch, isMobile: n.touch,
  })
  await context.addInitScript(() => {
    localStorage.setItem('ai4artsed_language', 'en')
    sessionStorage.setItem('lat_lab_fp_promptA', 'a red house by the sea')
    sessionStorage.setItem('lat_lab_fp_promptB', 'a blue house by the sea')
  })
  await fetch(`${baseUrl}/api/__test__/new-place`, { method: 'POST' })
  const page = await context.newPage()
  page.setDefaultTimeout(PAGE_TIMEOUT_MS)
  await page.goto(`${baseUrl}/latent-lab/dimension-explorer`)
  const first = page.locator('.shell-bar-center button.fl-run').first()
  await first.waitFor({ state: 'visible' })
  await page.waitForFunction(() => {
    const b = document.querySelectorAll('.shell-bar-center button.fl-run')[0]
    return b && !b.disabled && b.classList.contains('ready')
  })
  const before = (await probes()).closed_by_reader.length
  const opened = (await probes()).opened.length
  if (n.touch) await first.tap(); else await first.click()
  await page.waitForSelector('.shell-bar-center button.fl-run.running.cancellable rect.fl-stop')
  for (let i = 0; i < 100 && (await probes()).opened.length <= opened; i++) await page.waitForTimeout(100)
  if (!n.touch) await page.mouse.move(1, height - 1)
  await page.waitForTimeout(250)
  const running = await page.evaluate(numberedState)
  let hover = running
  if (!n.touch) {
    await first.hover()
    await page.waitForTimeout(250)
    hover = await page.evaluate(numberedState)
  }
  if (n.touch) await first.tap(); else await first.click()
  await page.waitForFunction(() => {
    const b = document.querySelectorAll('.shell-bar-center button.fl-run')[0]
    return b && !b.classList.contains('running')
  })
  let serverSawTheStop = false
  for (let i = 0; i < 50; i++) {
    if ((await probes()).closed_by_reader.length > before) { serverSawTheStop = true; break }
    await page.waitForTimeout(100)
  }
  const stopped = await page.evaluate(numberedState)
  await context.close()
  return { touch: n.touch, viewport: n.viewport, running, hover, stopped, serverSawTheStop }
}

try {
  browser = await chromium.launch({ executablePath: chromiumPath, headless: true })
  const measurements = []
  for (const c of spec.cases) measurements.push(await oneCase(c))
  const numbered = []
  for (const n of spec.numbered || []) numbered.push(await numberedCase(n))
  await browser.close()
  clearTimeout(watchdog)
  process.stdout.write(JSON.stringify({ measurements, numbered }) + '\n')
} catch (err) {
  await fail(err)
}
