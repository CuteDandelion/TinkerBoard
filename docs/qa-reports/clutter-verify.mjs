import { chromium } from '../../web/node_modules/playwright/index.mjs'
import { mkdir } from 'node:fs/promises'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = join(dirname(fileURLToPath(import.meta.url)))
const outDir = join(root, 'clutter-verify')
await mkdir(outDir, { recursive: true })

const browser = await chromium.launch({ headless: true })
const context = await browser.newContext({
  viewport: { width: 1280, height: 800 },
})
const page = await context.newPage()
await page.addInitScript(() => localStorage.clear())
await page.goto('http://127.0.0.1:5173/', { waitUntil: 'domcontentloaded' })
await page.waitForSelector('.isoflow-host')

async function dump(tag) {
  const data = await page.evaluate(() => {
    const tb = window.__TINKERBOARD__ || {}
    const items = tb.model?.items || []
    const balloons = [...document.querySelectorAll('.ql-editor')].map((el) =>
      (el.textContent || '').replace(/\s+/g, ' ').trim(),
    )
    const assistants = [...document.querySelectorAll('.chat-assistant')].map(
      (el) => (el.textContent || '').trim(),
    )
    const chips = [...document.querySelectorAll('.working-label, .status-label, .working-chip')].map(
      (el) => (el.textContent || '').trim(),
    )
    const cards = [...document.querySelectorAll('.choice-card')].map((el) =>
      (el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 160),
    )
    const tooltips = [...document.querySelectorAll('[role="tooltip"], .isoflow-tooltip')].map(
      (el) => (el.textContent || '').replace(/\s+/g, ' ').trim(),
    )
    return {
      running: tb.running,
      awaitingChoice: tb.awaitingChoice,
      phaseSummary: tb.phaseSummary,
      itemCount: items.length,
      items: items.map((item) => ({
        name: item.name,
        description: (item.description || '').slice(0, 160),
      })),
      balloons,
      assistants,
      chips: chips.filter(Boolean).slice(-6),
      cards,
      tooltips,
      lastMessages: (tb.messages || []).slice(-6).map((m) => ({
        role: m.role,
        content: (m.content || '').slice(0, 280),
        outcome: m.outcome,
      })),
    }
  })
  await page.screenshot({ path: join(outDir, `${tag}.png`) })
  return data
}

async function send(text) {
  const composer = page.getByPlaceholder('Ask the board…')
  await composer.click()
  await composer.fill(text)
  await composer.press('Enter')
}

async function waitQuiet(timeoutMs) {
  const start = Date.now()
  while (Date.now() - start < timeoutMs) {
    const state = await page.evaluate(() => {
      const tb = window.__TINKERBOARD__ || {}
      return { running: tb.running, awaiting: tb.awaitingChoice, items: tb.model?.items?.length || 0 }
    })
    if (!state.running) return state
    await page.waitForTimeout(1000)
  }
  return page.evaluate(() => {
    const tb = window.__TINKERBOARD__ || {}
    return { running: tb.running, awaiting: tb.awaitingChoice, items: tb.model?.items?.length || 0, timeout: true }
  })
}

const log = { steps: [] }

await send(
  "I'd like to build a photo-sharing app for about 50k users. What's the best architecture, and how should I set it up and deploy on AWS?",
)
await waitQuiet(120000)
log.steps.push({ tag: 'after-prompt', ...(await dump('01-cards')) })

const cardCount = await page.locator('.choice-card').count()
if (cardCount >= 2) {
  await page.locator('.choice-card').nth(1).click()
  await page.keyboard.press('Enter')
}
await waitQuiet(180000)
log.steps.push({ tag: 'after-approve', ...(await dump('02-drawn')) })

await send('the design is too cluttered together')
await waitQuiet(90000)
log.steps.push({ tag: 'after-clutter', ...(await dump('03-clutter')) })

await send('spread the boxes out, they overlap')
await waitQuiet(90000)
log.steps.push({ tag: 'after-spread', ...(await dump('04-spread')) })

await send('move the CDN further left')
await waitQuiet(90000)
log.steps.push({ tag: 'after-move', ...(await dump('05-move')) })

const host = page.locator('.isoflow-host')
const box = await host.boundingBox()
if (box) {
  await page.mouse.move(box.x + box.width * 0.45, box.y + box.height * 0.4)
  await page.waitForTimeout(400)
}
log.steps.push({ tag: 'after-hover', ...(await dump('06-hover')) })

await page.evaluate((payload) => {
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' })
  window.__CLUTTER_VERIFY__ = payload
}, log)

const { writeFile } = await import('node:fs/promises')
await writeFile(join(outDir, 'walk.json'), JSON.stringify(log, null, 2))
await browser.close()
console.log(JSON.stringify({
  outDir,
  tags: log.steps.map((s) => ({
    tag: s.tag,
    items: s.itemCount,
    awaiting: s.awaitingChoice,
    cards: s.cards?.length,
    lastAssistant: s.assistants?.at(-1)?.slice(0, 200),
    lastUser: s.lastMessages?.filter((m) => m.role === 'user').at(-1)?.content?.slice(0, 80),
  })),
}, null, 2))
