import { chromium } from 'playwright'
import { mkdir } from 'node:fs/promises'
import { resolve } from 'node:path'

const base = process.env.WORKBENCH_URL ?? 'http://localhost:5176'
const output = resolve('../docs/screenshots')
await mkdir(output, { recursive: true })
const browser = await chromium.launch({ headless: true })
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1, reducedMotion: 'reduce' })
const failures = []
page.on('pageerror', (error) => failures.push(error.message))

async function capture(route, file, fullPage = true) {
  await page.goto(`${base}${route}`, { waitUntil: 'networkidle' })
  await page.locator('h1').first().waitFor()
  await page.screenshot({ path: resolve(output, file), fullPage, animations: 'disabled' })
  console.log(`Captured ${file}`)
}

try {
  await capture('/', '01-farm-advisor.png')
  await capture('/capabilities', '02-mcp-capabilities.png')
  await capture('/knowledge/about', '03-about-project.png')
  await capture('/knowledge/architecture', '04-architecture.png')
  await capture('/knowledge/code', '05-explain-the-code.png')
  await capture('/knowledge/tools', '06-tools-and-frameworks.png')
  await capture('/knowledge/glossary', '07-term-glossary.png')
  await capture('/quiz', '08-check-understanding.png')
  await capture('/api', '09-api-explorer.png')
  await capture('/docs/', '10-swagger.png')
  await page.goto(`${base}/`, { waitUntil: 'networkidle' })
  await page.getByLabel('Demo identity').selectOption('demo-admin')
  await page.locator('.admin-nav').waitFor()
  await capture('/admin', '13-admin-observability.png')
  await page.setViewportSize({ width: 390, height: 844 })
  await capture('/knowledge/tools', '11-tools-mobile.png')
  await capture('/', '12-farm-advisor-mobile.png')
  if (failures.length) throw new Error(`Browser errors: ${failures.join('; ')}`)
} finally {
  await browser.close()
}