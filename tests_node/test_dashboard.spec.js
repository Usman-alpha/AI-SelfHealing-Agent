/**
 * Dashboard Test Suite - Node.js / JavaScript Edition
 * Dashboard selectors are stable between v1 and v2.
 */

const { test, expect } = require('@playwright/test');

const BASE_URL = 'http://localhost:8765';

async function login(page) {
  await page.goto(BASE_URL);
  await page.fill('#username', 'admin');
  await page.fill('#password', 'password123');
  await page.click('#login-btn');
  await page.waitForURL(`${BASE_URL}/dashboard.html`);
}

test('test_dashboard_page_loads', async ({ page }) => {
  await login(page);
  await expect(page).toHaveURL(`${BASE_URL}/dashboard.html`);
  await expect(page).toHaveTitle('TechCorp - Dashboard');
});

test('test_dashboard_title_visible', async ({ page }) => {
  await login(page);
  const title = page.locator('#dashboard-title');
  await expect(title).toBeVisible();
  await expect(title).toContainText('Dashboard');
});

test('test_stats_cards_visible', async ({ page }) => {
  await login(page);
  await expect(page.locator('#card-tests')).toBeVisible();
  await expect(page.locator('#card-pass')).toBeVisible();
  await expect(page.locator('#card-fail')).toBeVisible();
});

test('test_results_table_visible', async ({ page }) => {
  await login(page);
  await expect(page.locator('#test-results-table')).toBeVisible();
});

test('test_logout_button_visible', async ({ page }) => {
  await login(page);
  await expect(page.locator('#logout-btn')).toBeVisible();
});

test('test_logout_returns_to_login', async ({ page }) => {
  await login(page);
  await page.click('#logout-btn');
  await expect(page).toHaveURL(`${BASE_URL}/index.html`);
});
