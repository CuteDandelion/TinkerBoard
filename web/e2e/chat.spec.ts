import { expect, test } from '@playwright/test'
import path from 'node:path'

const shots = path.join(process.cwd(), '..', 'docs', 'qa-reports', '2026-08-23-chat')

test('composer is quiet, send/enter stay on screen', async ({ page }) => {
  await page.goto('/')
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForSelector('.isoflow-host')

  await expect(page.getByText('Ask the board to design or edit this project.')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Send' })).toBeDisabled()
  await page.screenshot({ path: path.join(shots, '01-empty.png') })

  const composer = page.getByPlaceholder('Ask the board…')
  await composer.click()
  await composer.press('Enter')
  await expect(page.getByText('Ask the board to design or edit this project.')).toBeVisible()

  await composer.fill('Hello board')
  await expect(page.getByRole('button', { name: 'Send' })).toBeEnabled()
  await composer.press('Shift+Enter')
  await expect(composer).toHaveValue('Hello board\n')

  const box = await composer.boundingBox()
  expect(box).toBeTruthy()
  expect((box?.y ?? 0) + (box?.height ?? 0)).toBeLessThan(800)

  await page.getByRole('button', { name: 'Hide chat' }).click()
  await expect.poll(async () => page.evaluate(() => window.__TINKERBOARD__.chatCollapsed)).toBe(true)
  await page.screenshot({ path: path.join(shots, '02-collapsed.png') })
})

test('refresh restores the architecture choice gate', async ({ page }) => {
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
        messages: unknown[]
        pendingGate?: unknown
        brief?: unknown
      }>
    }
    const project = store.projects[0]
    project.messages = [
      {
        role: 'user',
        content:
          "I'd like to build a photo-sharing app for about 50k users. What's the best architecture, and how should I set it up and deploy on AWS?",
      },
    ]
    project.brief = {
      title: 'Containers on ECS',
      summary: 'ALB + ECS + RDS for 50k AWS users',
      placement: 'aws',
      scale: '50k users',
      tradeoffs: ['Steady cost', 'More ops'],
      zones: ['Public edge', 'App', 'Data'],
    }
    project.pendingGate = {
      phaseSummary: 'Drafting three AWS designs',
      choices: [
        {
          id: 'serverless',
          key: 1,
          title: 'Serverless edge',
          summary: 'CloudFront, API Gateway, Lambda, and S3.',
          tradeoffs: ['Low ops', 'Cold starts at 50k'],
          zones: ['Public edge', 'App', 'Data'],
        },
        {
          id: 'containers',
          key: 2,
          title: 'Containers on ECS',
          summary: 'ALB, ECS, RDS, and Redis.',
          tradeoffs: ['Steady cost', 'More ops'],
          zones: ['Public edge', 'App', 'Data'],
        },
        {
          id: 'kubernetes',
          key: 3,
          title: 'EKS control plane',
          summary: 'EKS, RDS, and ElastiCache.',
          tradeoffs: ['Scale headroom', 'Lock-in and cost'],
          zones: ['Public edge', 'App', 'Data'],
        },
      ],
    }
    return store
  })
  await page.addInitScript((store) => {
    localStorage.setItem('tinkerboard.v1', JSON.stringify(store))
  }, seeded)
  await page.reload()
  await page.waitForSelector('.isoflow-host')

  await expect(page.getByText('Pick a design')).toBeVisible()
  await expect(page.getByRole('button', { name: /Serverless edge/ })).toBeVisible()
  await expect(page.getByRole('button', { name: /Containers on ECS/ })).toBeVisible()
  await expect(page.getByRole('button', { name: /EKS control plane/ })).toBeVisible()
  await expect(page.getByRole('button', { name: 'None of these' })).toBeVisible()
  await expect(page.getByText('Or type what you want instead.')).toBeVisible()
  await expect(page.locator('.choice-card')).toHaveCount(3)
  const logBox = await page.locator('.chat-log').boundingBox()
  expect(logBox).toBeTruthy()
  for (let index = 0; index < 3; index += 1) {
    const cardBox = await page.locator('.choice-card').nth(index).boundingBox()
    expect(cardBox, `choice card ${index + 1} should be on screen`).toBeTruthy()
    expect(cardBox!.y).toBeGreaterThanOrEqual((logBox?.y ?? 0) - 2)
    expect(cardBox!.y + cardBox!.height).toBeLessThanOrEqual(
      (logBox?.y ?? 0) + (logBox?.height ?? 0) + 2,
    )
  }
  await expect(page.getByRole('button', { name: /on-prem|I'll type|no preference/i })).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Stop' })).toBeVisible()
  const composer = page.getByPlaceholder('Ask the board…')
  await expect(composer).toBeEnabled()
  await expect(composer).not.toBeDisabled()
  await expect.poll(async () =>
    page.evaluate(() => ({
      awaiting: window.__TINKERBOARD__.awaitingChoice,
      count: window.__TINKERBOARD__.choices.length,
      summary: window.__TINKERBOARD__.phaseSummary,
      brief: window.__TINKERBOARD__.brief,
    })),
  ).toEqual({
    awaiting: true,
    count: 3,
    summary: 'Pick a design',
    brief: {
      title: 'Containers on ECS',
      summary: 'ALB + ECS + RDS for 50k AWS users',
      placement: 'aws',
      scale: '50k users',
      tradeoffs: ['Steady cost', 'More ops'],
      zones: ['Public edge', 'App', 'Data'],
    },
  })

  await page.keyboard.press('2')
  await expect(page.getByRole('button', { name: /Containers on ECS/ })).toHaveAttribute(
    'aria-pressed',
    'true',
  )
})

test('replace gate chip and composer stay usable', async ({ page }) => {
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
        messages: unknown[]
        pendingGate?: unknown
      }>
    }
    store.projects[0].messages = [
      {
        role: 'user',
        content: "I don't like this, show me other architectures",
      },
    ]
    store.projects[0].pendingGate = {
      phaseSummary: 'Drafting three AWS designs',
      choices: [
        {
          id: 'keep-surgical',
          key: 1,
          title: 'Update this board',
          summary: 'Keep the current nodes and edit them in place.',
          tradeoffs: ['Prior nodes stay', 'No full redraw'],
          zones: [],
        },
        {
          id: 'replace-board',
          key: 2,
          title: 'Replace with a new design',
          summary: 'Clear the board, then pick a new architecture.',
          tradeoffs: ['Wipes existing nodes', 'Fresh layout'],
          zones: [],
        },
      ],
    }
    return store
  })
  await page.addInitScript((store) => {
    localStorage.setItem('tinkerboard.v1', JSON.stringify(store))
  }, seeded)
  await page.reload()
  await page.waitForSelector('.isoflow-host')

  await expect(page.getByText('Keep this board or replace it?')).toBeVisible()
  await expect(page.getByRole('button', { name: /Update this board/ })).toBeVisible()
  await expect(page.getByRole('button', { name: /Replace with a new design/ })).toBeVisible()
  await expect(page.getByRole('button', { name: 'None of these' })).toHaveCount(0)
  await expect(page.getByText('Or type what you want instead.')).toHaveCount(0)
  await expect(page.getByPlaceholder('Ask the board…')).toBeEnabled()
  await expect.poll(async () =>
    page.evaluate(() => ({
      awaiting: window.__TINKERBOARD__.awaitingChoice,
      count: window.__TINKERBOARD__.choices.length,
      summary: window.__TINKERBOARD__.phaseSummary,
    })),
  ).toEqual({
    awaiting: true,
    count: 2,
    summary: 'Keep this board or replace it?',
  })

  await page.keyboard.press('2')
  await expect(page.getByRole('button', { name: /Replace with a new design/ })).toHaveAttribute(
    'aria-pressed',
    'true',
  )
})

test('expand Done shows todos only, not tool-call lines', async ({ page }) => {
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
        messages: unknown[]
      }>
    }
    store.projects[0].messages = [
      {
        role: 'user',
        content: 'Add a web app, an API, and Postgres, connected.',
      },
      {
        role: 'assistant',
        content:
          'Added a Web App, an API, and Postgres so the API can scale independently.',
        activity: [
          'added Web App · -4,0',
          'added API · 0,0',
          'added Postgres · 6,0',
        ],
        todos: [
          { id: '1', title: 'Search icons for alb', status: 'done' },
          { id: '2', title: 'Add Web App at -4,0', status: 'done' },
          { id: '3', title: 'Add API at 0,0', status: 'done' },
          { id: '4', title: 'Add Postgres at 6,0', status: 'done' },
        ],
        outcome: 'done',
      },
    ]
    return store
  })
  await page.addInitScript((store) => {
    localStorage.setItem('tinkerboard.v1', JSON.stringify(store))
  }, seeded)
  await page.reload()
  await page.waitForSelector('.isoflow-host')

  const done = page.getByRole('button', { name: /Done/ })
  await expect(done).toBeVisible()
  await expect(page.locator('.todo-item')).toHaveCount(0)
  await expect(page.locator('.activity-line')).toHaveCount(0)
  await expect(page.locator('.todo-list .tool-line')).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Tools' })).toHaveCount(0)
  await done.click()
  await expect(page.locator('.todo-item')).toHaveCount(4)
  await expect(page.locator('.activity-line')).toHaveCount(0)
  await expect(page.locator('.todo-list .tool-line')).toHaveCount(0)
  await expect(page.getByText('Search icons for alb')).toBeVisible()
  await expect(page.getByText('Add Web App at -4,0')).toBeVisible()
  await expect(page.getByText('added Web App · -4,0')).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Tools' })).toHaveCount(0)
})

test('error outcome chip is Error not Stopped', async ({ page }) => {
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
      projects: Array<{ messages: unknown[] }>
    }
    store.projects[0].messages = [
      { role: 'user', content: 'hello' },
      {
        role: 'assistant',
        content: "Couldn't reach the agent.",
        outcome: 'error',
      },
    ]
    return store
  })
  await page.addInitScript((store) => {
    localStorage.setItem('tinkerboard.v1', JSON.stringify(store))
  }, seeded)
  await page.reload()
  await page.waitForSelector('.isoflow-host')

  await expect(page.locator('.working-label')).toHaveText('Error')
  await expect(page.locator('.working-label')).not.toHaveText('Stopped')
  await expect(page.getByText("Couldn't reach the agent.")).toBeVisible()
})

test('later Done reply does not leave a live Stopped chip', async ({ page }) => {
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
      projects: Array<{ messages: unknown[] }>
    }
    store.projects[0].messages = [
      { role: 'user', content: 'looks good' },
      {
        role: 'assistant',
        content: '',
        outcome: 'stopped',
        todos: [{ id: '1', title: 'Connect Redis to Missing Node', status: 'failed' }],
      },
      { role: 'user', content: 'thanks, did you catch the game last night?' },
      {
        role: 'assistant',
        content: 'I missed it — hope the right team won.',
        outcome: 'done',
      },
    ]
    return store
  })
  await page.addInitScript((store) => {
    localStorage.setItem('tinkerboard.v1', JSON.stringify(store))
  }, seeded)
  await page.reload()
  await page.waitForSelector('.isoflow-host')

  await expect(page.getByText('I missed it — hope the right team won.')).toBeVisible()
  await expect(page.locator('.working-label').filter({ hasText: 'Stopped' })).toHaveCount(0)
})

async function seedFilledBoard(page: import('@playwright/test').Page) {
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
          views: Array<{ items: unknown[] }>
        }
        brief?: unknown
      }>
    }
    const project = store.projects[0]
    project.model.items = [
      { id: 'web', name: 'Web App', description: 'Serves the photo UI. Sized for 50k users.', icon: 'server' },
      { id: 'api', name: 'API', description: 'JSON handlers. Autoscale 4–8 tasks, ~500 rps.', icon: 'function-module' },
    ]
    project.model.views[0].items = [
      { id: 'web', tile: { x: 0, y: 0 } },
      { id: 'api', tile: { x: 2, y: 0 } },
    ]
    project.brief = {
      title: 'Containers on ECS',
      summary: 'ALB + ECS + RDS for 50k AWS users',
      placement: 'aws',
      scale: '50k users',
      tradeoffs: ['Steady cost', 'More ops'],
      zones: ['Public edge', 'App', 'Data'],
    }
    return store
  })
  await page.addInitScript((store) => {
    localStorage.setItem('tinkerboard.v1', JSON.stringify(store))
  }, seeded)
  await page.reload()
  await page.waitForSelector('.isoflow-host')
}

function mockChatStream(page: import('@playwright/test').Page, text: string) {
  return page.route('**/api/chat/stream', async (route) => {
    const body = [
      'event: token',
      `data: ${JSON.stringify({ text })}`,
      '',
      'event: done',
      'data: {}',
      '',
    ].join('\n')
    await route.fulfill({
      status: 200,
      contentType: 'text/event-stream',
      body,
    })
  })
}

test('filled board weather has no replace cards and keeps items', async ({ page }) => {
  await seedFilledBoard(page)
  await mockChatStream(page, 'I only edit this architecture board.')
  const before = await page.evaluate(() =>
    window.__TINKERBOARD__.model.items.map((item) => item.id),
  )
  expect(before).toEqual(['web', 'api'])
  await page.getByPlaceholder('Ask the board…').fill("what's the weather")
  await page.getByRole('button', { name: 'Send' }).click()
  await expect(page.getByText('I only edit this architecture board.')).toBeVisible()
  await expect(page.getByRole('button', { name: /Update this board/ })).toHaveCount(0)
  await expect(page.getByRole('button', { name: /Replace with a new design/ })).toHaveCount(0)
  await expect(page.locator('.choice-card')).toHaveCount(0)
  const after = await page.evaluate(() =>
    window.__TINKERBOARD__.model.items.map((item) => item.id),
  )
  expect(after).toEqual(before)
})

test('filled board spread has no Update vs Replace cards', async ({ page }) => {
  await seedFilledBoard(page)
  await mockChatStream(page, 'Kept Containers on ECS. Spread the existing nodes farther apart.')
  await page.getByPlaceholder('Ask the board…').fill('spread the boxes out, they overlap')
  await page.getByRole('button', { name: 'Send' }).click()
  await expect(
    page.getByText('Kept Containers on ECS. Spread the existing nodes farther apart.'),
  ).toBeVisible()
  await expect(page.getByRole('button', { name: /Update this board/ })).toHaveCount(0)
  await expect(page.getByRole('button', { name: /Replace with a new design/ })).toHaveCount(0)
  await expect(page.locator('.choice-card')).toHaveCount(0)
})

test('speaker classes and relative time distinguish turns', async ({ page }) => {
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
      projects: Array<{ messages: unknown[] }>
    }
    store.projects[0].messages = [
      { role: 'user', content: 'hello', at: new Date().toISOString() },
      {
        role: 'assistant',
        content: 'Hello. I can help design or edit the architecture on this board.',
        at: new Date().toISOString(),
      },
    ]
    return store
  })
  await page.addInitScript((store) => {
    localStorage.setItem('tinkerboard.v1', JSON.stringify(store))
  }, seeded)
  await page.reload()
  await page.waitForSelector('.isoflow-host')
  await expect(page.locator('.chat-turn-user[data-speaker="user"]')).toHaveCount(1)
  await expect(page.locator('.chat-turn-assistant[data-speaker="assistant"]')).toHaveCount(1)
  await expect(page.locator('.chat-turn-user .chat-speaker')).toHaveText('You')
  await expect(page.locator('.chat-turn-assistant .chat-speaker')).toHaveText('Board')
  await expect(page.locator('.chat-turn-user .chat-time')).toHaveText('just now')
  await expect(page.locator('.chat-user')).toBeVisible()
  await expect(page.locator('.chat-assistant')).toBeVisible()
})

test('always-on balloons are names; hover tooltip keeps description', async ({ page }) => {
  await seedFilledBoard(page)
  await expect(page.locator('.isoflow-host')).toContainText('Web App')
  await expect(page.locator('.isoflow-host')).toContainText('API')
  const balloons = await page.locator('.isoflow-host .ql-editor').allTextContents()
  for (const text of balloons) {
    const compact = text.replace(/\s+/g, ' ').trim()
    expect(compact).not.toMatch(/Autoscale|Sized for|Single-AZ|managed|self-hosted/i)
    if (compact) {
      expect(['Web App', 'API']).toContain(compact)
    }
  }
  const web = page.locator('.isoflow-host').getByText('Web App', { exact: true }).first()
  await web.hover()
  const tip = page.locator('[role="tooltip"]')
  await expect(tip).toBeVisible()
  await expect(tip.locator('.isoflow-tooltip-name')).toHaveText('Web App')
  await expect(tip.locator('.isoflow-tooltip-desc')).toContainText('Serves the photo UI')
  await expect(tip.locator('.isoflow-tooltip-config')).toBeVisible()
  await expect(tip.locator('.isoflow-tooltip-config')).toContainText(
    /50k|sized for|autoscale|rps|burst|managed/i,
  )
  await expect(page.locator('.node-settings, .yaml-inspector, [data-node-settings]')).toHaveCount(0)
})

test('hover tooltip splits autoscales into the config clause', async ({ page }) => {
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
          views: Array<{ items: unknown[] }>
        }
      }>
    }
    const project = store.projects[0]
    project.model.items = [
      {
        id: 'cf',
        name: 'CloudFront',
        description:
          'Global CDN that caches photos and API responses at edge locations, autoscales to 50k users.',
        icon: 'server',
      },
    ]
    project.model.views[0].items = [{ id: 'cf', tile: { x: 0, y: 0 } }]
    return store
  })
  await page.addInitScript((store) => {
    localStorage.setItem('tinkerboard.v1', JSON.stringify(store))
  }, seeded)
  await page.reload()
  await page.waitForSelector('.isoflow-host')
  const node = page.locator('.isoflow-host').getByText('CloudFront', { exact: true }).first()
  await node.hover()
  const tip = page.locator('[role="tooltip"]')
  await expect(tip).toBeVisible()
  await expect(tip.locator('.isoflow-tooltip-name')).toHaveText('CloudFront')
  await expect(tip.locator('.isoflow-tooltip-desc')).toContainText(/cdn|caches/i)
  await expect(tip.locator('.isoflow-tooltip-desc')).not.toContainText(/autoscales/i)
  await expect(tip.locator('.isoflow-tooltip-config')).toBeVisible()
  await expect(tip.locator('.isoflow-tooltip-config')).toContainText(/autoscale|50k|managed|rps|burst/i)
})

test('clearing storage then reload drops the prior transcript', async ({ page }) => {
  await page.goto('/')
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForSelector('.isoflow-host')
  const seeded = await page.evaluate(() => {
    const raw = localStorage.getItem('tinkerboard.v1')
    if (!raw) {
      throw new Error('missing store')
    }
    const store = JSON.parse(raw) as { projects: Array<{ messages: unknown[] }> }
    store.projects[0].messages = [
      { role: 'user', content: 'hello', at: new Date().toISOString() },
      {
        role: 'assistant',
        content: 'Hello. I can help design or edit the architecture on this board.',
        at: new Date().toISOString(),
      },
    ]
    return store
  })
  await page.addInitScript((store) => {
    if (sessionStorage.getItem('tinkerboard-cleared') === '1') {
      return
    }
    localStorage.setItem('tinkerboard.v1', JSON.stringify(store))
  }, seeded)
  await page.reload()
  await page.waitForSelector('.isoflow-host')
  await expect(page.locator('.chat-user')).toBeVisible()
  await page.evaluate(() => {
    sessionStorage.setItem('tinkerboard-cleared', '1')
    localStorage.clear()
  })
  await page.reload()
  await page.waitForSelector('.isoflow-host')
  await expect(page.getByText('Ask the board to design or edit this project.')).toBeVisible()
  await expect(page.locator('.chat-user')).toHaveCount(0)
  await expect(page.locator('.chat-assistant')).toHaveCount(0)
})

test('composer queues follow-up while running and sends after done', async ({ page }) => {
  await page.goto('/')
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForSelector('.isoflow-host')

  let calls = 0
  const bodies: string[] = []
  let releaseFirst: () => void = () => {}
  const firstHold = new Promise<void>((resolve) => {
    releaseFirst = resolve
  })
  await page.route('**/api/chat/stream', async (route) => {
    calls += 1
    const raw = route.request().postData() || ''
    bodies.push(raw)
    if (calls === 1) {
      await firstHold
      const body = [
        'event: token',
        `data: ${JSON.stringify({ text: 'Hello. I can help design or edit the architecture on this board.' })}`,
        '',
        'event: done',
        'data: {}',
        '',
      ].join('\n')
      await route.fulfill({ status: 200, contentType: 'text/event-stream', body })
      return
    }
    const body = [
      'event: token',
      `data: ${JSON.stringify({ text: "You're welcome." })}`,
      '',
      'event: done',
      'data: {}',
      '',
    ].join('\n')
    await route.fulfill({ status: 200, contentType: 'text/event-stream', body })
  })

  const composer = page.getByPlaceholder('Ask the board…')
  await composer.fill('hello')
  await page.getByRole('button', { name: 'Send' }).click()
  await expect.poll(async () => page.evaluate(() => window.__TINKERBOARD__.running)).toBe(true)
  await composer.fill('thanks')
  await composer.press('Enter')
  await expect(page.locator('.composer-queued')).toContainText('thanks')
  await expect.poll(async () => page.evaluate(() => window.__TINKERBOARD__.queuedSend)).toBe(
    'thanks',
  )
  expect(calls).toBe(1)
  releaseFirst()
  await expect(page.getByText("You're welcome.")).toBeVisible()
  await expect.poll(() => calls).toBe(2)
  expect(bodies[1]).toContain('thanks')
  await expect(page.locator('.chat-turn-user .chat-user').nth(1)).toHaveText('thanks')
  await expect(page.locator('.choice-card')).toHaveCount(0)
})

test('Stop drops the queued follow-up', async ({ page }) => {
  await page.goto('/')
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForSelector('.isoflow-host')

  let calls = 0
  let releaseFirst: () => void = () => {}
  const firstHold = new Promise<void>((resolve) => {
    releaseFirst = resolve
  })
  await page.route('**/api/chat/stream', async (route) => {
    calls += 1
    if (calls === 1) {
      await firstHold
    }
    try {
      const body = [
        'event: token',
        `data: ${JSON.stringify({ text: 'Hello.' })}`,
        '',
        'event: done',
        'data: {}',
        '',
      ].join('\n')
      await route.fulfill({ status: 200, contentType: 'text/event-stream', body })
    } catch {
      // aborted
    }
  })

  const composer = page.getByPlaceholder('Ask the board…')
  await composer.fill('hello')
  await page.getByRole('button', { name: 'Send' }).click()
  await expect.poll(async () => page.evaluate(() => window.__TINKERBOARD__.running)).toBe(true)
  await composer.fill('thanks')
  await composer.press('Enter')
  await expect.poll(async () => page.evaluate(() => window.__TINKERBOARD__.queuedSend)).toBe(
    'thanks',
  )
  await page.getByRole('button', { name: 'Stop' }).click()
  await expect.poll(async () => page.evaluate(() => window.__TINKERBOARD__.queuedSend)).toBe(null)
  releaseFirst()
  await expect.poll(async () => page.evaluate(() => window.__TINKERBOARD__.running)).toBe(false)
  expect(calls).toBe(1)
  await expect(page.locator('.chat-turn-user .chat-user')).toHaveCount(1)
  await expect(page.locator('.chat-turn-user .chat-user')).toHaveText('hello')
})

test('quota banner survives New project', async ({ page }) => {
  await page.goto('/')
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForSelector('.isoflow-host')

  await page.evaluate(() => {
    const fill = (size: number) => {
      const filler = 'x'.repeat(size)
      for (let i = 0; i < 10_000; i += 1) {
        try {
          localStorage.setItem(`pad-${size}-${i}`, filler)
        } catch {
          return
        }
      }
    }
    fill(256 * 1024)
    fill(16 * 1024)
    fill(1024)
    fill(64)
    fill(8)
  })

  await page.getByRole('button', { name: 'Untitled' }).click()
  await page.getByRole('menuitem', { name: 'Rename' }).click()
  await page.getByLabel('Project name').fill('Quota board')
  await page.getByLabel('Project name').press('Enter')
  await expect(page.getByText("Couldn't save this board. Storage is full.")).toBeVisible()

  await page.getByRole('button', { name: /Quota board|Untitled/ }).click()
  await page.getByRole('menuitem', { name: 'New project' }).click()
  await expect(page.getByText("Couldn't save this board. Storage is full.")).toBeVisible()
})

function sseBody(
  events: Array<{ event: string; data: unknown }>,
): string {
  return events
    .flatMap((item) => [`event: ${item.event}`, `data: ${JSON.stringify(item.data)}`, ''])
    .join('\n')
}

const PLAN_TODOS = [
  { id: '1', title: 'Add CloudFront CDN at -8,4', status: 'pending' },
  { id: '2', title: 'Connect CloudFront CDN to Web App', status: 'pending' },
]

const PLAN_PREVIEW_HINT =
  'Here is what I would change — send another message to adjust, or confirm to draw.'

const PLAN_CHOICES = [
  {
    id: 'do-it',
    key: 1,
    title: 'Confirm',
    summary: PLAN_PREVIEW_HINT,
    tradeoffs: [],
    zones: [],
    todos: PLAN_TODOS,
  },
]

test('hello chip is Writing a reply, never Updating the board', async ({ page }) => {
  await page.goto('/')
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForSelector('.isoflow-host')

  let release: () => void = () => {}
  const held = new Promise<void>((resolve) => {
    release = resolve
  })
  await page.route('**/api/chat/stream', async (route) => {
    await held
    await route.fulfill({
      status: 200,
      contentType: 'text/event-stream',
      body: sseBody([
        { event: 'phase', data: { phase: 'plan', summary: 'Writing a reply' } },
        {
          event: 'token',
          data: { text: 'Hello. I can help design or edit the architecture on this board.' },
        },
        { event: 'done', data: {} },
      ]),
    })
  })

  await page.getByPlaceholder('Ask the board…').fill('hello')
  await page.getByRole('button', { name: 'Send' }).click()
  await expect.poll(async () => page.evaluate(() => window.__TINKERBOARD__.running)).toBe(true)
  const inflight = await page.locator('.working-label').textContent()
  expect(inflight).toBe('Writing a reply')
  expect(inflight).not.toMatch(/^(Thinking|Planning|Working|Checking|Updating the board)$/i)
  expect(inflight).not.toBe('Updating the board')
  expect(inflight).not.toBe('Working on your question')
  await expect(page.locator('.choice-card')).toHaveCount(0)
  release()
  await expect(page.getByText('Hello. I can help design or edit the architecture on this board.')).toBeVisible()
  await expect(page.locator('.choice-card')).toHaveCount(0)
})

test('plan gate skip on filled chitchat', async ({ page }) => {
  await seedFilledBoard(page)
  await mockChatStream(page, 'I only edit this architecture board.')
  const before = await page.evaluate(() =>
    window.__TINKERBOARD__.model.items.map((item) => item.id),
  )
  await page.getByPlaceholder('Ask the board…').fill("what's the weather")
  await page.getByRole('button', { name: 'Send' }).click()
  await expect(page.getByText('I only edit this architecture board.')).toBeVisible()
  await expect(page.getByRole('button', { name: /Do it/ })).toHaveCount(0)
  await expect(page.getByRole('button', { name: /Change the plan/ })).toHaveCount(0)
  await expect(page.getByRole('button', { name: /^Confirm$/ })).toHaveCount(0)
  await expect(page.getByRole('button', { name: /Update this board/ })).toHaveCount(0)
  await expect(page.getByRole('button', { name: /Keep this board/ })).toHaveCount(0)
  await expect(page.locator('.choice-card')).toHaveCount(0)
  const after = await page.evaluate(() =>
    window.__TINKERBOARD__.model.items.map((item) => item.id),
  )
  expect(after).toEqual(before)
})

test('plan preview on surgical shows Confirm, composer stays enabled, Escape cancels', async ({
  page,
}) => {
  await page.goto('/')
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForSelector('.isoflow-host')
  await page.route('**/api/chat/stream', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'text/event-stream',
      body: sseBody([
        { event: 'phase', data: { phase: 'plan', summary: 'Adding CloudFront CDN' } },
        { event: 'todos', data: { todos: PLAN_TODOS } },
        { event: 'choices', data: { options: PLAN_CHOICES } },
        { event: 'done', data: { await: 'choice' } },
      ]),
    })
  })
  await page.getByPlaceholder('Ask the board…').fill('Add a CDN in front of the web app.')
  await page.getByRole('button', { name: 'Send' }).click()
  await expect(page.locator('.working-label')).toHaveText('Adding CloudFront CDN')
  await expect(page.locator('.working-label')).not.toHaveText('Do it or change the plan?')
  await expect(page.locator('.choice-hint')).toHaveText(PLAN_PREVIEW_HINT)
  await expect(page.locator('.choice-card').filter({ hasText: 'Confirm' })).toBeVisible()
  await expect(page.locator('.choice-card').filter({ hasText: 'Change the plan' })).toHaveCount(0)
  await expect(page.locator('.todo-title').filter({ hasText: 'Add CloudFront CDN at -8,4' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'None of these' })).toHaveCount(0)
  await expect(page.locator('.choice-card')).toHaveCount(1)
  const composer = page.getByPlaceholder('Ask the board…')
  await expect(composer).toBeEnabled()
  await expect(composer).not.toBeDisabled()
  await page.keyboard.press('1')
  await expect(page.locator('.choice-card').filter({ hasText: 'Confirm' })).toHaveAttribute(
    'aria-pressed',
    'true',
  )
  const before = await page.evaluate(() => window.__TINKERBOARD__.model.items.length)
  await page.keyboard.press('Escape')
  await expect(page.locator('.working-label')).toHaveText('Stopped')
  const after = await page.evaluate(() => window.__TINKERBOARD__.model.items.length)
  expect(after).toBe(before)
})

test('plan preview renders duplicate todo ids without React key errors', async ({ page }) => {
  const consoleErrors: string[] = []
  page.on('console', (message) => {
    if (message.type() === 'error') {
      consoleErrors.push(message.text())
    }
  })
  await page.goto('/')
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForSelector('.isoflow-host')
  const duplicateIdTodos = [
    { id: '1', title: 'Search icons for API Gateway', status: 'pending' },
    { id: '1', title: 'Add API Gateway at -4,0', status: 'pending' },
  ]
  await page.route('**/api/chat/stream', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'text/event-stream',
      body: sseBody([
        { event: 'phase', data: { phase: 'plan', summary: 'Adding API Gateway' } },
        { event: 'todos', data: { todos: duplicateIdTodos } },
        {
          event: 'choices',
          data: {
            options: [
              {
                ...PLAN_CHOICES[0],
                todos: duplicateIdTodos,
              },
            ],
          },
        },
        { event: 'done', data: { await: 'choice' } },
      ]),
    })
  })

  await page.getByPlaceholder('Ask the board…').fill('Add API Gateway.')
  await page.getByRole('button', { name: 'Send' }).click()
  await expect(page.locator('.todo-item')).toHaveCount(2)
  await expect(page.getByText('Search icons for API Gateway')).toBeVisible()
  await expect(page.getByText('Add API Gateway at -4,0')).toBeVisible()
  expect(consoleErrors.filter((line) => line.includes('same key'))).toEqual([])
})

test('plan preview typed revise does not mutate and composer stays enabled', async ({
  page,
}) => {
  await page.goto('/')
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForSelector('.isoflow-host')
  let posts = 0
  await page.route('**/api/chat/stream', async (route) => {
    posts += 1
    if (posts === 1) {
      await route.fulfill({
        status: 200,
        contentType: 'text/event-stream',
        body: sseBody([
          { event: 'phase', data: { phase: 'plan', summary: 'Adding CloudFront CDN' } },
          { event: 'todos', data: { todos: PLAN_TODOS } },
          { event: 'choices', data: { options: PLAN_CHOICES } },
          { event: 'done', data: { await: 'choice' } },
        ]),
      })
      return
    }
    await route.fulfill({
      status: 200,
      contentType: 'text/event-stream',
      body: sseBody([
        { event: 'phase', data: { phase: 'plan', summary: 'Adding Redis' } },
        {
          event: 'todos',
          data: {
            todos: [{ id: '1', title: 'Add Redis at 0,0', status: 'pending' }],
          },
        },
        {
          event: 'choices',
          data: {
            options: [
              {
                id: 'do-it',
                key: 1,
                title: 'Confirm',
                summary: PLAN_PREVIEW_HINT,
                tradeoffs: [],
                zones: [],
                todos: [{ id: '1', title: 'Add Redis at 0,0', status: 'pending' }],
              },
            ],
          },
        },
        { event: 'done', data: { await: 'choice' } },
      ]),
    })
  })
  const composer = page.getByPlaceholder('Ask the board…')
  await composer.fill('Add a CDN in front of the web app.')
  await page.getByRole('button', { name: 'Send' }).click()
  await expect(page.locator('.todo-title').filter({ hasText: 'Add CloudFront CDN at -8,4' })).toBeVisible()
  await expect(composer).toBeEnabled()
  const before = await page.evaluate(() => window.__TINKERBOARD__.model.items.length)
  await composer.fill('add Redis')
  await page.getByRole('button', { name: 'Send' }).click()
  await expect(page.locator('.todo-title').filter({ hasText: 'Add Redis at 0,0' })).toBeVisible()
  await expect(page.locator('.working-label')).toHaveText('Adding Redis')
  await expect(composer).toBeEnabled()
  const after = await page.evaluate(() => window.__TINKERBOARD__.model.items.length)
  expect(after).toBe(before)
  expect(after).toBe(0)
})

test('architecture pick then plan gate before any items', async ({ page }) => {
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
      projects: Array<{ messages: unknown[]; pendingGate?: unknown }>
    }
    store.projects[0].messages = [
      {
        role: 'user',
        content:
          "I'd like to build a photo-sharing app for about 50k users. What's the best architecture, and how should I set it up and deploy on AWS?",
      },
    ]
    store.projects[0].pendingGate = {
      phaseSummary: 'Pick a design',
      choices: [
        {
          id: 'serverless',
          key: 1,
          title: 'Serverless edge',
          summary: 'CloudFront, API Gateway, Lambda, and S3.',
          tradeoffs: ['Low ops', 'Cold starts at 50k'],
          zones: ['Public edge', 'App', 'Data'],
        },
        {
          id: 'containers',
          key: 2,
          title: 'Containers on ECS',
          summary: 'ALB, ECS, RDS, and Redis.',
          tradeoffs: ['Steady cost', 'More ops'],
          zones: ['Public edge', 'App', 'Data'],
        },
        {
          id: 'kubernetes',
          key: 3,
          title: 'EKS control plane',
          summary: 'EKS, RDS, and ElastiCache.',
          tradeoffs: ['Scale headroom', 'Lock-in and cost'],
          zones: ['Public edge', 'App', 'Data'],
        },
      ],
    }
    return store
  })
  await page.addInitScript((store) => {
    localStorage.setItem('tinkerboard.v1', JSON.stringify(store))
  }, seeded)
  await page.reload()
  await page.waitForSelector('.isoflow-host')
  await expect(page.locator('.choice-card')).toHaveCount(3)

  await page.route('**/api/chat/stream', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'text/event-stream',
      body: sseBody([
        { event: 'phase', data: { phase: 'propose', summary: 'Drawing Containers on ECS' } },
        { event: 'todos', data: { todos: PLAN_TODOS } },
        { event: 'phase', data: { phase: 'propose', summary: 'Adding CloudFront CDN' } },
        { event: 'choices', data: { options: PLAN_CHOICES } },
        { event: 'done', data: { await: 'choice' } },
      ]),
    })
  })

  await page.keyboard.press('2')
  await page.keyboard.press('Enter')
  await expect(page.locator('.working-label')).toHaveText('Adding CloudFront CDN')
  await expect(page.locator('.working-label')).not.toHaveText('Do it or change the plan?')
  await expect(page.locator('.choice-card').filter({ hasText: 'Confirm' })).toBeVisible()
  await expect(page.locator('.choice-card').filter({ hasText: 'Change the plan' })).toHaveCount(0)
  await expect(page.locator('.todo-title').filter({ hasText: 'Add CloudFront CDN at -8,4' })).toBeVisible()
  await expect(page.locator('.choice-card')).toHaveCount(1)
  await expect(page.getByRole('button', { name: 'None of these' })).toHaveCount(0)
  await expect(page.getByPlaceholder('Ask the board…')).toBeEnabled()
  const items = await page.evaluate(() => window.__TINKERBOARD__.model.items.length)
  expect(items).toBe(0)
})

test('wipe uses Confirm wipe / No; surgical CDN uses plan gate', async ({ page }) => {
  await seedFilledBoard(page)
  await page.route('**/api/chat/stream', async (route) => {
    let lastUser = ''
    try {
      const payload = JSON.parse(route.request().postData() || '{}') as {
        messages?: Array<{ role?: string; content?: string }>
      }
      const users = (payload.messages ?? []).filter((row) => row.role === 'user')
      lastUser = users.at(-1)?.content ?? ''
    } catch {
      lastUser = route.request().postData() || ''
    }
    const wipe = /redraw|from scratch|wipe the board/i.test(lastUser)
    if (wipe) {
      await route.fulfill({
        status: 200,
        contentType: 'text/event-stream',
        body: sseBody([
          {
            event: 'phase',
            data: { phase: 'plan', summary: 'Wipe this board?' },
          },
          {
            event: 'choices',
            data: {
              options: [
                {
                  id: 'confirm-wipe',
                  key: 1,
                  title: 'Confirm wipe',
                  summary: 'Remove every item on this board this turn.',
                  tradeoffs: ['Empties the canvas'],
                  zones: [],
                },
                {
                  id: 'keep-board',
                  key: 2,
                  title: 'No',
                  summary: 'Leave the current architecture in place.',
                  tradeoffs: ['Board unchanged'],
                  zones: [],
                },
              ],
            },
          },
          { event: 'done', data: { await: 'choice' } },
        ]),
      })
      return
    }
    await route.fulfill({
      status: 200,
      contentType: 'text/event-stream',
      body: sseBody([
        { event: 'phase', data: { phase: 'plan', summary: 'Adding CloudFront CDN' } },
        { event: 'todos', data: { todos: PLAN_TODOS } },
        { event: 'choices', data: { options: PLAN_CHOICES } },
        { event: 'done', data: { await: 'choice' } },
      ]),
    })
  })

  await page.getByPlaceholder('Ask the board…').fill('redraw the whole board from scratch')
  await page.getByRole('button', { name: 'Send' }).click()
  await expect(page.locator('.working-label')).toHaveText('Wipe this board?')
  await expect(page.locator('.choice-card').filter({ hasText: 'Confirm wipe' })).toBeVisible()
  await expect(page.locator('.choice-card .choice-title').filter({ hasText: /^No$/ })).toBeVisible()
  await expect(page.locator('.choice-card').filter({ hasText: 'Update this board' })).toHaveCount(0)
  await expect(page.locator('.choice-card').filter({ hasText: 'Replace with a new design' })).toHaveCount(0)
  await expect(page.locator('.choice-card').filter({ hasText: 'Clear the board' })).toHaveCount(0)
  await expect(page.locator('.choice-card').filter({ hasText: 'Do it' })).toHaveCount(0)
  await expect(page.locator('.choice-card')).toHaveCount(2)
  await page.getByRole('button', { name: 'Stop' }).click()
  await expect(page.locator('.working-label').last()).toHaveText('Stopped')

  await page.getByPlaceholder('Ask the board…').fill('Add a CDN in front of the web app.')
  await page.getByRole('button', { name: 'Send' }).click()
  await expect(page.locator('.working-block.is-running .working-label')).toHaveText(
    'Adding CloudFront CDN',
  )
  await expect(page.locator('.working-label').filter({ hasText: 'Stopped' })).toHaveCount(0)
  await expect(page.locator('.choice-card').filter({ hasText: 'Confirm' })).toBeVisible()
  await expect(page.locator('.choice-card').filter({ hasText: 'Change the plan' })).toHaveCount(0)
  await expect(page.locator('.choice-card').filter({ hasText: /Update this board/ })).toHaveCount(0)
  await expect(page.locator('.choice-card')).toHaveCount(1)
  await expect(page.getByPlaceholder('Ask the board…')).toBeEnabled()
})

test('refresh restores the plan approval gate', async ({ page }) => {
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
      projects: Array<{ messages: unknown[]; pendingGate?: unknown }>
    }
    store.projects[0].messages = [
      { role: 'user', content: 'Add a CDN in front of the web app.' },
    ]
    store.projects[0].pendingGate = {
      phaseSummary: 'Adding CloudFront CDN',
      todos: [
        { id: '1', title: 'Add CloudFront CDN at -8,4', status: 'pending' },
        { id: '2', title: 'Connect CloudFront CDN to Web App', status: 'pending' },
      ],
      choices: [
        {
          id: 'do-it',
          key: 1,
          title: 'Confirm',
          summary:
            'Here is what I would change — send another message to adjust, or confirm to draw.',
          tradeoffs: [],
          zones: [],
          todos: [
            { id: '1', title: 'Add CloudFront CDN at -8,4', status: 'pending' },
          ],
        },
      ],
    }
    return store
  })
  await page.addInitScript((store) => {
    localStorage.setItem('tinkerboard.v1', JSON.stringify(store))
  }, seeded)
  await page.reload()
  await page.waitForSelector('.isoflow-host')
  await expect(page.locator('.working-label')).toHaveText('Adding CloudFront CDN')
  await expect(page.locator('.choice-card').filter({ hasText: 'Confirm' })).toBeVisible()
  await expect(page.locator('.choice-card').filter({ hasText: 'Change the plan' })).toHaveCount(0)
  await expect(page.locator('.todo-title').filter({ hasText: 'Add CloudFront CDN at -8,4' })).toBeVisible()
  await expect(page.locator('.choice-card')).toHaveCount(1)
  await expect(page.getByPlaceholder('Ask the board…')).toBeEnabled()
  await expect.poll(async () =>
    page.evaluate(() => ({
      awaiting: window.__TINKERBOARD__.awaitingChoice,
      count: window.__TINKERBOARD__.choices.length,
      summary: window.__TINKERBOARD__.phaseSummary,
    })),
  ).toEqual({
    awaiting: true,
    count: 1,
    summary: 'Adding CloudFront CDN',
  })
})

test('generate that searched icons lists Search icons todos under Done, not Tools', async ({
  page,
}) => {
  await page.goto('/')
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForSelector('.isoflow-host')

  await page.route('**/api/chat/stream', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'text/event-stream',
      body: sseBody([
        { event: 'phase', data: { phase: 'execute', summary: 'Searching icons for alb' } },
        {
          event: 'tool',
          data: {
            name: 'search_icons',
            query: 'alb',
            summary: 'Searching icons for alb',
          },
        },
        {
          event: 'todos',
          data: {
            todos: [
              { id: '1', title: 'Search icons for alb', status: 'done' },
              { id: '2', title: 'Add ALB at 0,0', status: 'in_progress' },
              { id: '3', title: 'Connect ALB to ECS', status: 'pending' },
            ],
          },
        },
        {
          event: 'tool',
          data: { name: 'add_item', summary: 'added ALB · -8,4' },
        },
        {
          event: 'diagram',
          data: { items: [{ id: '1', name: 'ALB' }] },
        },
        {
          event: 'todos',
          data: {
            todos: [
              { id: '1', title: 'Search icons for alb', status: 'done' },
              { id: '2', title: 'Add ALB at 0,0', status: 'done' },
              { id: '3', title: 'Connect ALB to ECS', status: 'done' },
            ],
          },
        },
        {
          event: 'debug',
          data: {
            slices: {
              history: { tokens: 30, percent: 20, est: true },
              diagram: { tokens: 120, percent: 80, est: true },
            },
          },
        },
        {
          event: 'token',
          data: { text: 'Added an ALB so the app can scale at this traffic.' },
        },
        { event: 'done', data: {} },
      ]),
    })
  })

  await page.getByPlaceholder('Ask the board…').fill('Add an ALB in front of the web app.')
  await page.getByRole('button', { name: 'Send' }).click()
  await expect(page.getByText('Added an ALB so the app can scale at this traffic.')).toBeVisible()
  await expect(page.locator('.chat-assistant')).not.toContainText('{')
  await expect(page.locator('.chat-assistant')).not.toContainText('search_icons')
  await expect(page.locator('.chat-assistant')).not.toContainText('tool_call_id')
  await expect(page.getByRole('button', { name: 'Tools' })).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'How I got here' })).toHaveCount(0)
  await expect(page.locator('.rationale-text')).toHaveCount(0)
  await expect(page.locator('.activity-line')).toHaveCount(0)
  await expect(page.locator('.todo-list .tool-line')).toHaveCount(0)
  await expect(page.locator('.todo-item')).toHaveCount(0)

  const done = page.getByRole('button', { name: /Done/ })
  await expect(done).toBeVisible()
  await done.click()
  await expect(page.getByText('Search icons for alb')).toBeVisible()
  await expect(page.getByText('Add ALB at 0,0')).toBeVisible()
  await expect(page.getByText('Connect ALB to ECS')).toBeVisible()
  await expect(page.locator('.activity-line')).toHaveCount(0)
  await expect(page.locator('.todo-list .tool-line')).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Tools' })).toHaveCount(0)
  await expect(page.getByText('added ALB · -8,4')).toHaveCount(0)
})

test('inspector is hidden until opened and shows context thought and trace', async ({ page }) => {
  await page.goto('/')
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForSelector('.isoflow-host')

  await expect(page.locator('[data-inspector]')).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Observability' })).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Debug' })).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Inspector' })).toBeVisible()
  await expect(page.locator('.chat')).toBeVisible()
  await expect(page.locator('.canvas')).toBeVisible()

  await page.getByRole('button', { name: 'Inspector' }).click()
  await expect(page.locator('[data-inspector]')).toBeVisible()
  await expect(page.locator('[data-inspector-context]')).toBeVisible()
  await expect(page.locator('[data-inspector-thought]')).toBeVisible()
  await expect(page.locator('[data-inspector-trace]')).toBeVisible()
  await expect(page.locator('[data-inspector-log]')).toBeVisible()
  await expect(page.locator('[data-inspector]')).not.toContainText(/unknown/i)
  await expect(page.locator('[data-inspector]')).not.toContainText(/Compact soon/i)
  await expect(page.locator('[data-inspector]')).not.toContainText(/OPENCODE_KEY/)

  await page.route('**/api/chat/stream', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'text/event-stream',
      body: sseBody([
        {
          event: 'phase',
          data: {
            phase: 'finish',
            summary:
              'Writing a reply OPENAI_API_KEY="openai secret" ANTHROPIC_API_KEY=anthropic-secret api_key=generic-secret access_token=access-secret "OPENAI_API_KEY": "json secret" AWS_SECRET_ACCESS_KEY=aws-secret REFRESH_TOKEN=refresh-secret SESSION_TOKEN=session-secret PRIVATE_KEY=private-secret Bearer abcdefghijklmnop',
          },
        },
        {
          event: 'thought',
          data: { text: 'Considering the board.', call_count: 1 },
        },
        {
          event: 'thought',
          data: {
            text: 'Verifying coordinates: Lambda 3,0 corresponds to 2,0.',
            call_count: 2,
          },
        },
        {
          event: 'facts',
          data: {
            source: 'validation',
            title: 'Authoritative coordinates',
            coordinates: [
              {
                name: 'Lambda',
                approved: { x: 3, y: 0 },
                actual: { x: 3, y: 0 },
                match: true,
              },
            ],
          },
        },
        {
          event: 'trace',
          data: { name: 'plan', type: 'chain', parent: null, status: 'end' },
        },
        {
          event: 'trace',
          data: { name: 'llm', type: 'llm', parent: 'plan', status: 'end' },
        },
        {
          event: 'trace',
          data: { name: 'finish', type: 'chain', parent: null, status: 'end' },
        },
        {
          event: 'tool',
          data: {
            name: 'search_web',
            summary: 'Searching architecture references',
          },
        },
        {
          event: 'tool',
          data: {
            name: 'add_item',
            summary: 'added VPC · 2,-1 (unknown icon aws-vpc, using server)',
          },
        },
        {
          event: 'diagnostic',
          data: {
            level: 'warn',
            source: 'qa',
            message: 'wrong position VPC: expected 2,0; got 2,-1',
          },
        },
        { event: 'token', data: { text: 'Hello from the board.' } },
        {
          event: 'debug',
          data: {
            slices: {
              system: { tokens: 20, percent: 26, est: true },
              history: { tokens: 40, percent: 53, est: true },
              diagram: { tokens: 10, percent: 13, est: true },
              thought: { tokens: 6, percent: 8, est: true },
            },
          },
        },
        {
          event: 'debug',
          data: {
            slices: {
              system: { tokens: 4000, percent: 12, est: true },
              history: { tokens: 20000, percent: 63, est: true },
              diagram: { tokens: 4000, percent: 13, est: true },
              thought: { tokens: 4000, percent: 12, est: true },
            },
            tokens_in: 32000,
            tokens_out: 800,
            window: 32000 / 128000,
            conversation_tokens: 24000,
            conversation_window: 24000 / 128000,
            call_count: 2,
            run_tokens_in: 48000,
            run_tokens_out: 1200,
            peak_tokens_in: 32000,
            model_calls: [
              { call_count: 1 },
              { call_count: 2, tokens_in: 32000, tokens_out: 800 },
            ],
          },
        },
        { event: 'done', data: { tokens_in: 32000, tokens_out: 800 } },
      ]),
    })
  })

  await page.getByPlaceholder('Ask the board…').fill('hello')
  await page.getByRole('button', { name: 'Send' }).click()
  await expect(page.getByText('Hello from the board.')).toBeVisible()
  await expect(page.locator('.chat-assistant')).not.toContainText('Considering the board.')
  await expect(page.locator('[data-inspector-thought]')).toContainText('Considering the board.')
  await expect(page.locator('[data-inspector-thought]')).toContainText(
    'Unverified model reasoning',
  )
  await expect(page.locator('[data-inspector-thought]')).toContainText(
    'Lambda 3,0 corresponds to 2,0.',
  )
  const coordinateFacts = page.locator('[data-inspector-coordinate-facts]')
  await expect(coordinateFacts).toContainText('Authoritative coordinates')
  await expect(coordinateFacts).toContainText('Lambda')
  await expect(coordinateFacts).toContainText('Approved 3,0')
  await expect(coordinateFacts).toContainText('Actual 3,0')
  await expect(coordinateFacts).toContainText('Exact match')
  await expect(coordinateFacts).not.toContainText('2,0')
  await expect(page.locator('[data-thought-call="Model call 1"]')).toBeVisible()
  await expect(page.locator('[data-thought-call="Model call 2"]')).toBeVisible()
  await page.getByRole('searchbox', { name: 'Filter thought' }).fill('Verifying coordinates')
  await expect(page.locator('[data-thought-call="Model call 1"]')).toHaveCount(0)
  const latestThought = page.locator('[data-thought-call="Model call 2"]')
  await expect(latestThought).toBeVisible()
  await latestThought.locator('summary').click()
  await expect(latestThought).not.toHaveAttribute('open', '')
  await page.getByRole('searchbox', { name: 'Filter thought' }).fill('')
  await expect(latestThought).not.toHaveAttribute('open', '')
  await expect(page.locator('[data-inspector-trace]')).toContainText('plan')
  await expect(page.locator('[data-inspector-trace]')).toContainText('llm')
  await expect(page.locator('[data-inspector-trace]')).toContainText('finish')
  await expect(page.locator('[data-trace-node][data-trace-type="llm"]')).toBeVisible()
  await expect(page.locator('[data-inspector-window]')).toHaveText(
    '32,000 / 128,000 tokens (25.0%)',
  )
  await expect(page.locator('[data-inspector-context]')).toContainText('Current call')
  await expect(page.locator('[data-inspector-context]')).toContainText('Model call 2')
  await expect(page.locator('[data-inspector-context]')).toContainText(
    'Peak this run: 32,000 / 128,000 (25.0%)',
  )
  await expect(page.locator('[data-inspector-context]')).toContainText(
    'Retained conversation: 24,000 / 128,000 (18.8%)',
  )
  await expect(page.locator('[data-inspector-context]')).toContainText(
    'This turn total: 48,000 in · 1,200 out',
  )
  await expect(page.locator('[data-inspector-context]')).toContainText(
    'Current output: 800 tokens',
  )
  await expect(page.locator('[data-inspector-context]')).toContainText(
    'Estimated distribution',
  )
  await expect(page.locator('[data-inspector-context]')).toContainText('System')
  await expect(page.locator('[data-inspector-context]')).toContainText('History')
  await expect(page.locator('[data-inspector-context]')).toContainText('Thought')
  await expect(page.locator('[data-context-slice="history"]')).toContainText(
    '20,000 est. tokens (63%)',
  )
  await expect(page.locator('[data-debug-log-source="run"]')).toContainText(
    'Turn started',
  )
  await expect(page.locator('[data-debug-log-source="phase"]')).toContainText(
    'finish — Writing a reply [redacted]',
  )
  await expect(
    page.locator('[data-debug-log-source="tool"][data-debug-log-level="info"]'),
  ).toContainText(
    'Searching the web',
  )
  await expect(
    page.locator('[data-debug-log-source="tool"][data-debug-log-level="warn"]'),
  ).toContainText('unknown icon aws-vpc')
  await expect(
    page.locator('[data-debug-log-source="qa"][data-debug-log-level="warn"]'),
  ).toContainText('wrong position VPC')
  await expect(page.locator('[data-debug-log-source="model"]')).toHaveCount(2)
  await expect(page.locator('[data-debug-log-source="model"]').nth(0)).toContainText(
    'Call 1 — usage unavailable',
  )
  await expect(page.locator('[data-debug-log-source="model"]').nth(1)).toContainText(
    'Call 2 — 32,000 in / 800 out',
  )
  await expect(page.locator('[data-debug-log-source="stream"]')).toContainText(
    'Completed',
  )
  await expect(page.locator('[data-inspector-context]')).not.toContainText(/unknown/i)
  await expect(page.locator('[data-inspector]')).not.toContainText(/Compact soon/i)
  await expect(page.locator('[data-inspector]')).not.toContainText(/\d+ B \(/)
  await expect(page.locator('[data-inspector]')).not.toContainText(/OPENCODE_KEY/)
  await expect(page.locator('[data-inspector]')).not.toContainText(
    /OPENAI_API_KEY|ANTHROPIC_API_KEY|generic-secret|access-secret|json secret|AWS_SECRET_ACCESS_KEY|aws-secret|REFRESH_TOKEN|refresh-secret|SESSION_TOKEN|session-secret|PRIVATE_KEY|private-secret|abcdefghijklmnop/,
  )
  await expect(page.locator('.chat')).toBeVisible()
  await expect(page.locator('.canvas')).toBeVisible()

  await page.locator('[data-inspector]').click()
  await page.keyboard.press('`')
  await expect(page.locator('[data-inspector]')).toHaveCount(0)

  await page.getByRole('button', { name: 'Inspector' }).click()
  await expect(page.locator('[data-inspector-thought]')).toContainText('Considering the board.')
  await expect(page.locator('[data-inspector-trace]')).toContainText('plan')
  await page.getByRole('button', { name: 'Inspector' }).click()
  await expect(page.locator('[data-inspector]')).toHaveCount(0)

  await page.getByPlaceholder('Ask the board…').click()
  await page.keyboard.press('`')
  await expect(page.locator('[data-inspector]')).toHaveCount(0)
})

test('inspector clears stale call usage while the next model call is pending', async ({ page }) => {
  await page.goto('/')
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForSelector('.isoflow-host')
  await page.getByRole('button', { name: 'Inspector' }).click()

  await page.route('**/api/chat/stream', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'text/event-stream',
      body: sseBody([
        {
          event: 'debug',
          data: {
            slices: { history: { tokens: 100, percent: 100, est: true } },
            tokens_in: 1000,
            tokens_out: 100,
            call_count: 1,
            run_tokens_in: 1000,
            run_tokens_out: 100,
            peak_tokens_in: 1000,
          },
        },
        {
          event: 'debug',
          data: {
            slices: { history: { tokens: 200, percent: 100, est: true } },
            call_count: 2,
            run_tokens_in: 1000,
            run_tokens_out: 100,
            peak_tokens_in: 1000,
          },
        },
        { event: 'done', data: {} },
      ]),
    })
  })

  await page.getByPlaceholder('Ask the board…').fill('hello')
  await page.getByRole('button', { name: 'Send' }).click()
  await expect(page.locator('[data-inspector-context]')).toContainText('Model call 2')
  await expect(page.locator('[data-inspector-window]')).toHaveText(
    'est. 200 / 128,000 tokens (0.2%)',
  )
  await expect(page.locator('[data-inspector-context]')).not.toContainText('Current output')
})

test('inspector labels a no-model turn as a request estimate', async ({ page }) => {
  await page.goto('/')
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForSelector('.isoflow-host')
  await page.getByRole('button', { name: 'Inspector' }).click()

  await page.route('**/api/chat/stream', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'text/event-stream',
      body: sseBody([{ event: 'done', data: {} }]),
    })
  })

  await page.getByPlaceholder('Ask the board…').fill('keep this choice')
  await page.getByRole('button', { name: 'Send' }).click()

  await expect(page.locator('[data-inspector-context]')).toContainText('Request estimate')
  await expect(page.locator('[data-inspector-context]')).not.toContainText('Current call')
  await expect(page.locator('[data-inspector-context]')).not.toContainText('Run total')
})

test('inspector separates retained conversation growth from varying model calls', async ({
  page,
}) => {
  await page.goto('/')
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForSelector('.isoflow-host')
  await page.getByRole('button', { name: 'Inspector' }).click()

  let turn = 0
  await page.route('**/api/chat/stream', async (route) => {
    turn += 1
    const current = turn === 1 ? 846 : 721
    const retained = turn === 1 ? 300 : 550
    await route.fulfill({
      status: 200,
      contentType: 'text/event-stream',
      body: sseBody([
        { event: 'token', data: { text: `Reply ${turn}.` } },
        {
          event: 'debug',
          data: {
            tokens_in: current,
            tokens_out: 20,
            conversation_tokens: retained,
            conversation_window: retained / 128000,
            call_count: 1,
            run_tokens_in: current,
            run_tokens_out: 20,
            peak_tokens_in: current,
            slices: {
              system: { tokens: 500, percent: 60, est: true },
              history: { tokens: retained, percent: 40, est: true },
            },
          },
        },
        { event: 'done', data: { tokens_in: current, tokens_out: 20 } },
      ]),
    })
  })

  await page.getByPlaceholder('Ask the board…').fill('first turn')
  await page.getByRole('button', { name: 'Send' }).click()
  await expect(page.locator('[data-inspector-window]')).toContainText('846 / 128,000')
  await expect(page.locator('[data-inspector-context]')).toContainText(
    'Retained conversation: 300 / 128,000',
  )

  await page.getByPlaceholder('Ask the board…').fill('second turn')
  await page.getByRole('button', { name: 'Send' }).click()
  await expect(page.locator('[data-inspector-window]')).toContainText('721 / 128,000')
  await expect(page.locator('[data-inspector-context]')).toContainText(
    'Retained conversation: 550 / 128,000',
  )
  await expect(page.locator('[data-inspector-context]')).toContainText(
    'Current call varies by phase; retained conversation grows with the saved thread.',
  )
})

test('terminal stream error stays prominent and never logs completion', async ({ page }) => {
  await page.goto('/')
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForSelector('.isoflow-host')
  await page.getByRole('button', { name: 'Inspector' }).click()

  const noise = Array.from({ length: 220 }, (_, index) => ({
    event: 'tool',
    data: { name: 'add_item', summary: `added diagnostic item ${index} · ${index},0` },
  }))
  await page.route('**/api/chat/stream', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'text/event-stream',
      body: sseBody([
        ...noise,
        {
          event: 'error',
          data: { message: 'The agent hit the step limit.' },
        },
        { event: 'done', data: {} },
      ]),
    })
  })

  await page.getByPlaceholder('Ask the board…').fill('draw the architecture')
  await page.getByRole('button', { name: 'Send' }).click()

  await expect(page.locator('[data-terminal-error]')).toContainText(
    'The agent hit the step limit.',
  )
  await expect(page.locator('[data-terminal-error]')).toBeInViewport()
  await expect(page.locator('.working-label')).toHaveText('Error')
  await expect(page.locator('[data-debug-log-level="error"]')).toContainText(
    'The agent hit the step limit.',
  )
  await expect(page.locator('[data-debug-log-source="stream"]')).not.toContainText(
    'Completed',
  )
})

test('switching projects clears Inspector state from an aborted run', async ({ page }) => {
  await page.goto('/')
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForSelector('.isoflow-host')
  await page.getByRole('button', { name: 'Inspector' }).click()

  let release: (() => void) | undefined
  await page.route('**/api/chat/stream', async (route) => {
    await new Promise<void>((resolve) => {
      release = resolve
    })
    await route.fulfill({
      status: 200,
      contentType: 'text/event-stream',
      body: sseBody([{ event: 'done', data: {} }]),
    })
  })

  await page.getByPlaceholder('Ask the board…').fill('hello')
  await page.getByRole('button', { name: 'Send' }).click()
  await expect(page.locator('[data-debug-log-source="run"]')).toContainText('Turn started')
  await expect.poll(() => Boolean(release)).toBe(true)

  await page.locator('.project-btn').click()
  await page.getByRole('menuitem', { name: 'New project' }).click()
  release?.()

  await expect(page.locator('[data-inspector-log]')).toContainText('No run events yet.')
  await expect(page.locator('[data-inspector-window]')).toHaveCount(0)
  await expect(page.locator('[data-trace-node]')).toHaveCount(0)
  await expect(page.locator('[data-inspector-log]')).not.toContainText('Stopped by user')
})
