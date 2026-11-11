import { expect, test } from '@playwright/test'

test('farm request returns scoped evidence through MCP and LangGraph', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: /Better context/i })).toBeVisible()
  await expect(page.locator('.flow-map li')).toHaveCount(4)
  await page.getByRole('button', { name: /Build field advisory/i }).click()
  await expect(page.getByRole('region', { name: 'Advisory result' })).toBeVisible()
  await expect(page.getByText('Evidence provenance')).toBeVisible()
  await expect(page.getByText(/No equipment command is sent/)).toBeVisible()
})

test('all Knowledge Base topics have seven understanding questions', async ({ page }) => {
  await page.goto('/quiz')
  await expect(page.locator('.quiz-question')).toHaveCount(7)
  for (const title of ['Architecture & Trust Boundaries', 'Workflow & Infographics', 'Explain the Code', 'Tools & Frameworks', 'Term glossary', 'API Contracts']) {
    await page.getByRole('button', { name: new RegExp(title) }).click()
    await expect(page.locator('.quiz-question')).toHaveCount(7)
  }
})

test('API explorer and Swagger share the live OpenAPI contract', async ({ page }) => {
  await page.goto('/api')
  await expect(page.getByText(/operations · Farm Operations Advisor API/i)).toBeVisible()
  await expect(page.getByText('/api/v1/capabilities').first()).toBeVisible()
  const swagger = await page.context().newPage()
  await swagger.goto('/docs/')
  await expect(swagger.locator('.swagger-ui .opblock').first()).toBeVisible()
  await swagger.close()
})

test('administrator can inspect local telemetry and capability policy', async ({ page }) => {
  await page.goto('/')
  await page.getByLabel('Demo identity').selectOption('demo-admin')
  const policyLink = page.getByRole('link', { name: 'Capability policy' })
  await expect(policyLink).toBeVisible()
  await policyLink.click()
  await expect(page.getByRole('heading', { name: 'Capability controls' })).toBeVisible()
  await expect(page.getByText('HTTP requests observed')).toBeVisible()
  await expect(page.getByText('MCP tool calls observed')).toBeVisible()
})

test('key routes fit phone widths and the quiz is the final sidebar action', async ({ page }) => {
  for (const width of [1440, 390, 320]) {
    await page.setViewportSize({ width, height: 900 })
    for (const route of ['/', '/knowledge/about', '/knowledge/tools', '/knowledge/glossary', '/knowledge/code', '/quiz', '/api']) {
      await page.goto(route)
      await expect(page.locator('h1').first()).toBeVisible()
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)
      expect(overflow, `horizontal overflow on ${route} at ${width}px`).toBe(false)
    }
  }
  const links = await page.locator('.sidebar-bottom a').allTextContents()
  expect(links.at(-1)).toContain('Check My Understanding')
})