import { readFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'

test.beforeEach(({ page }) => { page.on('request', (r) => { if (!/^(http:\/\/localhost|blob:|data:)/.test(r.url())) throw new Error(`Unexpected request to ${r.url()}`) }) })
const csv = (text: string) => ({ name: 'x.csv', mimeType: 'text/csv', buffer: Buffer.from(text) })

test('accepts, rejects, reconsiders and saves', async ({ page }) => {
  await page.goto('/?lang=vi')
  const sure = page.getByRole('region', { name: 'Gần như chắc' }); await sure.waitFor(); const n = await sure.locator('li').count(); expect(n).toBeGreaterThan(5)
  await sure.locator('li').first().getByRole('button', { name: 'Không phải' }).click(); await expect(sure.locator('li').first()).toHaveClass(/no/)
  await page.getByRole('button', { name: 'Nhận hết nhóm này' }).click(); await expect(page.locator('.end h2')).toContainText(`Đã nhận ${n - 1} trong`)
  await sure.locator('li').first().getByRole('button', { name: 'Xét lại' }).click(); await sure.locator('li').first().getByRole('button', { name: 'Đúng' }).click(); await expect(page.locator('.end h2')).toContainText(`Đã nhận ${n} trong`)
  const wait = page.waitForEvent('download'); await page.getByRole('button', { name: 'Tải bảng đã ghép' }).click()
  const rows = readFileSync(await (await wait).path(), 'utf8').trim().split('\r\n'); expect(rows).toHaveLength(1 + 28 + 28 - n); expect(rows[1]).toContain('matched')
})
test('own files, another product, markup as text', async ({ page }) => {
  await page.goto('/?lang=en')
  await page.getByTestId('a').setInputFiles(csv('name,price\n<img src=x onerror=document.title=1> Canon EOS R50 camera,700\nLamp,5'))
  await page.getByTestId('b').setInputFiles(csv('title,cost\nCanon EOS R50 body,690\nCanon EOS R10 body,890\nChair,9'))
  const pair = page.locator('.pair').first(); await expect(pair).toContainText('<img src=x'); await expect(pair).toContainText('B is 1% cheaper')
  await pair.getByLabel('Another product').selectOption({ label: 'Canon EOS R10 body' }); await expect(pair.locator('.tag.b')).toContainText('R10')
})
test('changing files while results are shown never mixes old and new', async ({ page }) => {
  await page.goto('/?lang=en'); await page.locator('.pair').first().waitFor()
  await page.getByTestId('a').setInputFiles(csv('name,price\nOnly lamp,5')); await page.getByTestId('b').setInputFiles(csv('name,price\nOnly lamp,5')); await expect(page.locator('.pair')).toHaveCount(1)
})
test('explains an unreadable file', async ({ page }) => { await page.goto('/?lang=en'); await page.locator('.pair').first().waitFor(); await page.getByTestId('b').setInputFiles(csv('')); await expect(page.getByRole('alert')).toBeVisible() })
test('fits a phone', async ({ page }) => { await page.setViewportSize({ width: 390, height: 844 }); await page.goto('/?lang=vi'); await page.locator('.pair').first().waitFor(); expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390) })
