import { expect, test } from '@playwright/test'

test('empty chrome, collapse, projects, narrow', async ({ page }) => {
  await page.goto('/')
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForSelector('.isoflow-host')
  await expect(page.getByText('TinkerBoard')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Untitled' })).toBeVisible()
  await expect(page.getByText('Ask the board to design or edit this project.')).toBeVisible()
  await expect(page.getByPlaceholder('Ask the board…')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Add item' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Main menu' })).toHaveCount(0)

  const openHost = await page.locator('.isoflow-host').boundingBox()
  expect(openHost?.x).toBeGreaterThan(200)

  await page.getByRole('button', { name: 'Hide chat' }).click()
  await expect.poll(async () => {
    return page.evaluate(() => window.__TINKERBOARD__.chatCollapsed)
  }).toBe(true)
  await expect
    .poll(async () => (await page.locator('.isoflow-host').boundingBox())?.x ?? 999)
    .toBeLessThan(60)
  await expect(page.getByRole('button', { name: 'Add item' })).toBeVisible()

  await page.keyboard.press('[')
  await expect.poll(async () => {
    return page.evaluate(() => window.__TINKERBOARD__.chatCollapsed)
  }).toBe(false)

  await page.getByRole('button', { name: 'Untitled' }).click()
  await expect(page.getByRole('menuitem', { name: 'New project' })).toBeVisible()
  await expect(page.getByRole('menuitem', { name: 'Rename' })).toBeVisible()
  await expect(page.getByRole('menuitem', { name: 'Import' })).toBeVisible()
  await expect(page.getByRole('menuitem', { name: 'Export' })).toBeVisible()
  await expect(page.getByRole('menuitem', { name: 'Delete' })).toBeDisabled()
  await page.getByRole('menuitem', { name: 'New project' }).click()
  await expect.poll(async () => {
    return page.evaluate(() => window.__TINKERBOARD__.projects.length)
  }).toBe(2)
  const stored = await page.evaluate(() => localStorage.getItem('tinkerboard.v1') || '')
  expect(stored.length).toBeLessThan(100_000)
  const parsed = JSON.parse(stored) as { projects: { model: { icons?: unknown[] } }[] }
  for (const project of parsed.projects) {
    expect(project.model.icons?.length ?? 0).toBeLessThan(20)
  }

  await page.getByRole('button', { name: 'Untitled' }).click()
  await page.getByRole('menuitem', { name: 'Rename' }).click()
  await page.getByLabel('Project name').fill('Web stack')
  await page.getByLabel('Project name').press('Enter')
  await expect(page.getByRole('button', { name: 'Web stack' })).toBeVisible()

  await page.setViewportSize({ width: 390, height: 844 })
  await expect.poll(async () => {
    return page.evaluate(() => window.__TINKERBOARD__.chatCollapsed)
  }).toBe(true)
  await expect(page.getByRole('button', { name: 'Add item' })).toBeVisible()
})

test('broken Isoflow model from a replace dump does not crash the canvas', async ({ page }) => {
  await page.goto('/')
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForSelector('.isoflow-host')
  const seeded = await page.evaluate(() => {
    const raw = localStorage.getItem('tinkerboard.v1')
    if (!raw) {
      throw new Error('missing store')
    }
    const store = JSON.parse(raw) as {
      projects: Array<{
        model: {
          items: unknown[]
          views: Array<{
            items: unknown[]
            connectors?: unknown[]
          }>
        }
      }>
    }
    const project = store.projects[0]
    project.model.items = [
      { id: 'cf', name: 'CloudFront', description: 'CDN', icon: 'server' },
      { id: 'alb', name: 'ALB', description: 'Balancer', icon: 'server' },
    ]
    project.model.views[0].items = [
      { id: 'cf', tile: { x: -1.5, y: 4.5 } },
      { id: 'alb', tile: { x: 4, y: 0 } },
    ]
    project.model.views[0].connectors = [
      {
        id: 'broken',
        width: '2',
        anchors: [
          { id: 'a1', ref: { item: 'missing' } },
          { id: 'a2', ref: { item: 'alb' } },
        ],
      },
      {
        id: 'ok',
        anchors: [
          { id: 'b1', ref: { item: 'cf' } },
          { id: 'b2', ref: { item: 'alb' } },
        ],
      },
    ]
    return store
  })
  await page.addInitScript((store) => {
    localStorage.setItem('tinkerboard.v1', JSON.stringify(store))
  }, seeded)
  await page.reload()
  await page.waitForSelector('.isoflow-host')
  await expect(page.locator('.canvas-error')).toHaveCount(0)
  await expect(page.getByText('Couldn’t load the canvas')).toHaveCount(0)
  await expect(page.locator('.isoflow-host')).toContainText('CloudFront')
})

test('Isoflow board error boundary has Reload', async ({ page }) => {
  await page.goto('/')
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForSelector('.isoflow-host')

  const crashed = await page.evaluate(() => {
    const host = document.querySelector('.isoflow-host')
    if (!host) {
      return false
    }
    host.dispatchEvent(new Event('error'))
    return Boolean(document.querySelector('.canvas-error'))
  })
  expect(crashed).toBe(false)

  const source = await page.request.get('/src/canvas/IsoflowBoard.tsx')
  const text = await source.text()
  expect(text).toMatch(/Couldn’t load the canvas/)
  expect(text).toMatch(/Reload/)
  expect(text).toMatch(/window\.location\.reload/)
})

test('FossFLOW canvas mounts without React list-key warnings', async ({ page }) => {
  const keyWarnings: string[] = []
  page.on('console', (message) => {
    if (message.text().includes('Each child in a list should have a unique "key" prop')) {
      keyWarnings.push(message.text())
    }
  })

  await page.goto('/')
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForSelector('.isoflow-host')

  expect(keyWarnings).toEqual([])
})
