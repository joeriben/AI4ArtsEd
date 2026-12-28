// Browser half of devserver/tests/test_browser_stop_voices_canvas_reading.py.
//
// Drives the system Chromium through the Playwright in the frontend's
// node_modules (nothing installed, no browser downloaded). For every language
// of spec.locales a fresh context opens each of the three surfaces, starts a
// run, stops it, and reads what stands on the page and what reached the mock
// server. Reports ONE line of JSON on stdout; the verdict belongs to pytest.
//
//   node browser_stop_voices_canvas_reading.mjs <frontendDir> <baseUrl> <chromium> <spec>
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

const serverLog = async () => (await fetch(`${baseUrl}/api/__test__/log`)).json()

/** Wait until the mock server has noted what `found` looks for. */
async function untilTheServer(page, found, what) {
  for (let i = 0; i < 100; i++) {
    const log = await serverLog()
    if (found(log)) return log
    await page.waitForTimeout(100)
  }
  throw new Error(`the server never saw ${what}: ${JSON.stringify(await serverLog())}`)
}

async function open(locale, path) {
  const [width, height] = spec.viewport
  const context = await browser.newContext({ viewport: { width, height } })
  await context.addInitScript((lang) => localStorage.setItem('ai4artsed_language', lang), locale)
  await fetch(`${baseUrl}/api/__test__/new-place`, { method: 'POST' })
  await fetch(`${baseUrl}/api/__test__/reset`, { method: 'POST' })
  const page = await context.newPage()
  page.setDefaultTimeout(PAGE_TIMEOUT_MS)
  await page.goto(`${baseUrl}${path}`)
  // Help opens by itself on a surface seen for the first time, over the page.
  const help = page.locator('.chat-overlay .close-button')
  await help.waitFor({ state: 'visible' })
  await help.click()
  await help.waitFor({ state: 'hidden' })
  return { context, page }
}

/** Close the page and let the server notice what closed with it, so that no
 *  stream of this surface is written into the next one's log. */
async function leave(context, page) {
  await page.goto('about:blank')
  await page.waitForTimeout(800)
  await context.close()
}

const shot = async (page, name) => {
  if (spec.shots) await page.screenshot({ path: `${spec.shots}/${name}.png` })
}

async function voices(locale) {
  const { context, page } = await open(locale, '/latent-lab/voices')
  // The four columns in the order the page lists them.
  const ORDER = ['espeak', 'piper', 'supertonic', 'voxcpm']
  const column = (s) => page.locator('.vc-machine').nth(ORDER.indexOf(s))
  const trigger = (s) => column(s).locator('button.fl-run')
  await column('voxcpm').waitFor({ state: 'visible' })
  await page.locator('.vc-ask [role=textbox]').first().fill('Der Zug fährt um acht.')
  await page.waitForFunction(() =>
    [...document.querySelectorAll('.vc-machine button.fl-run')].every((b) => b.classList.contains('ready')))
  const state = () => page.evaluate(() => ({
    running: [...document.querySelectorAll('.vc-machine')].map((c) =>
      c.querySelector('button.fl-run').classList.contains('running')),
    warnings: [...document.querySelectorAll('.vc-machine .warn, .cmp-err')].map((e) => e.textContent.trim()),
    players: document.querySelectorAll('.vc-machine .ps-item').length,
    label: document.querySelector('.vc-machine .ps-item .vc-origin')?.textContent.trim() || '',
  }))
  const of = (running) => ({ supertonic: running[2], voxcpm: running[3] })
  const idle = await state()

  await trigger('supertonic').click()
  await trigger('voxcpm').click()
  await untilTheServer(page, (log) => log.filter((e) => e[0] === 'asked').length === 2, 'both utterances')
  await page.waitForTimeout(400)
  const runningBoth = of((await state()).running)
  await shot(page, `voices_${locale}_running`)

  await trigger('supertonic').click()
  await untilTheServer(page, (log) => log.some((e) => e[0] === 'closed'), 'the stream closed')
  await page.waitForTimeout(600)
  const after = await state()
  const log = await serverLog()
  const afterTheStop = {
    ...after, running: of(after.running),
    closed: log.filter((e) => e[0] === 'closed').map((e) => e[1]),
  }
  await shot(page, `voices_${locale}_stopped`)

  await trigger('espeak').click()
  await page.waitForSelector('.vc-machine .ps-item')
  const spoken = await state()
  await leave(context, page)
  return { idle, runningBoth, afterTheStop, spoken, log }
}

async function canvas(locale) {
  const { context, page } = await open(locale, '/canvas')
  const failures = []
  page.on('dialog', (d) => { failures.push(d.message()); d.dismiss().catch(() => {}) })
  const trigger = page.locator('.shell-bar-center button.fl-run')
  await trigger.waitFor({ state: 'visible' })
  // The board comes in as a file, through the button that imports one.
  const chooser = page.waitForEvent('filechooser')
  await page.locator('.shell-bar-right button.shell-btn:has(img.shell-icon)').first().click()
  await (await chooser).setFiles(spec.board)
  await page.waitForFunction(() =>
    document.querySelector('.shell-bar-center button.fl-run')?.classList.contains('ready'))
  const state = () => page.evaluate(() => {
    const b = document.querySelector('.shell-bar-center button.fl-run')
    const r = b.getBoundingClientRect()
    const met = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)
    return {
      overlay: !!document.querySelector('.execution-overlay'),
      running: b.classList.contains('running'),
      ready: b.classList.contains('ready'),
      cancellable: b.classList.contains('cancellable'),
      disabled: b.disabled,
      atItsPlace: !!met && b.contains(met),
      box: [r.left, r.top, r.width, r.height].map((v) => Math.round(v * 10) / 10),
      text: document.querySelector('.shell-page').innerText
        + [...document.querySelectorAll('.shell-page textarea')].map((e) => e.value).join('\n'),
      errors: [...document.querySelectorAll('.shell-page [class*="error"]')]
        .filter((e) => e.getClientRects().length).map((e) => `${e.className}: ${e.textContent.trim()}`),
    }
  })
  const idle = await state()
  await trigger.click()
  await page.waitForSelector('.execution-overlay')
  await untilTheServer(page, (log) => log.some((e) => e[0] === 'asked'), 'the run')
  await page.waitForTimeout(400)
  const running = await state()
  await shot(page, `canvas_${locale}_running`)
  const [x, y, w, h] = running.box
  await page.mouse.click(x + w / 2, y + h / 2)
  await untilTheServer(page, (log) => log.some((e) => e[0] === 'cancel'), 'the stop')
  await page.waitForSelector('.execution-overlay', { state: 'detached' })
  await page.waitForTimeout(600)
  const stopped = await state()
  stopped.errors.push(...failures)
  await shot(page, `canvas_${locale}_stopped`)
  const log = await serverLog()
  await leave(context, page)
  return { idle, running, stopped, log }
}

async function reading(locale) {
  const { context, page } = await open(locale, '/latent-lab/image-understanding')
  const trigger = page.locator('.shell-bar-center button.fl-run')
  await trigger.waitFor({ state: 'visible' })
  await page.locator('.vla-case input[type="file"]').first().setInputFiles(spec.picture)
  await page.waitForFunction(() =>
    document.querySelector('.shell-bar-center button.fl-run')?.classList.contains('ready'))
  await trigger.click()
  await page.waitForFunction(() => document.querySelector('.vla-reading')?.textContent.trim())
  await shot(page, `reading_${locale}_running`)
  await trigger.click()
  await untilTheServer(page, (log) => log.some((e) => e[0] === 'closed'), 'the stream closed')
  await page.waitForTimeout(600)
  const stopped = await page.evaluate(() => {
    const b = document.querySelector('.shell-bar-center button.fl-run')
    const texts = (sel) => [...document.querySelectorAll(sel)].map((e) => e.textContent.trim()).filter(Boolean)
    return {
      running: b.classList.contains('running'),
      ready: b.classList.contains('ready'),
      readings: texts('.vla-reading'),
      notes: texts('.vla-note'),
      errors: texts('.vla-error'),
    }
  })
  await shot(page, `reading_${locale}_stopped`)
  const log = await serverLog()
  await leave(context, page)
  return { stopped, log }
}

try {
  browser = await chromium.launch({ executablePath: chromiumPath, headless: true })
  const out = { voices: {}, canvas: {}, reading: {} }
  for (const locale of spec.locales) {
    out.voices[locale] = await voices(locale)
    out.canvas[locale] = await canvas(locale)
    out.reading[locale] = await reading(locale)
  }
  await browser.close()
  clearTimeout(watchdog)
  process.stdout.write(JSON.stringify(out) + '\n')
} catch (err) {
  await fail(err)
}
