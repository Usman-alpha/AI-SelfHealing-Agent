/**
 * Login Page Test Suite - Node.js / JavaScript Edition
 * Written for TechCorp Portal v1.
 *
 * IMPORTANT: These tests use v1 selectors.
 * When the app is updated to v2, selectors break and the
 * self-healing agent automatically repairs them.
 *
 * Broken selectors (v1 -> v2):
 *   #username      -> #user-email
 *   #password      -> #user-password
 *   #login-btn     -> .btn-signin
 *   #error-message -> #login-error
 */

const { test, expect } = require('@playwright/test');

const BASE_URL = 'http://localhost:8765';

test('test_login_page_loads', async ({ page }) => {
  await page.goto(BASE_URL);
  await expect(page).toHaveTitle('TechCorp - Login');
});

test('test_login_valid_credentials', async ({ page }) => {
  await page.goto(BASE_URL);

  // SELECTOR: #username (will break in v2 -> #user-email)
  await page.fill('#username', 'admin');

  // SELECTOR: #password (will break in v2 -> #user-password)
  await page.fill('#password', 'password123');

  // SELECTOR: #login-btn (will break in v2 -> .btn-signin)
  await page.click('#login-btn');

  await expect(page).toHaveURL(`${BASE_URL}/dashboard.html`);
});

test('test_login_invalid_password', async ({ page }) => {
  await page.goto(BASE_URL);

  // SELECTOR: #username (will break in v2)
  await page.fill('#username', 'admin');

  // SELECTOR: #password (will break in v2)
  await page.fill('#password', 'wrongpassword');

  // SELECTOR: #login-btn (will break in v2)
  await page.click('#login-btn');

  // SELECTOR: #error-message (will break in v2 -> #login-error)
  const error = page.locator('#error-message');
  await expect(error).toBeVisible();
});

test('test_username_field_accepts_input', async ({ page }) => {
  await page.goto(BASE_URL);

  // SELECTOR: #username (will break in v2)
  await page.fill('#username', 'testuser');

  // SELECTOR: #username (will break in v2)
  const value = await page.inputValue('#username');
  expect(value).toBe('testuser');
});

test('test_password_field_is_masked', async ({ page }) => {
  await page.goto(BASE_URL);

  // SELECTOR: #password (will break in v2)
  const inputType = await page.locator('#password').getAttribute('type');
  expect(inputType).toBe('password');
});

test('test_login_button_is_visible', async ({ page }) => {
  await page.goto(BASE_URL);

  // SELECTOR: #login-btn (will break in v2)
  const btn = page.locator('#login-btn');
  await expect(btn).toBeVisible();
  await expect(btn).toBeEnabled();
});
