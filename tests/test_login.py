"""
Login page test suite - Written for TechCorp Portal v1.

IMPORTANT: These tests were written against v1 of the app.
When the app is updated to v2, selectors will break and the
self-healing agent will automatically repair them.

Broken selectors (v1 -> v2):
  - #username      -> #user-email
  - #password      -> #user-password
  - #login-btn     -> .btn-signin
  - #error-message -> #login-error
"""

import pytest
from playwright.sync_api import Page, expect


BASE_URL = "http://localhost:8765"


@pytest.mark.login
def test_login_page_loads(page: Page):
    """Verify the login page loads with correct title."""
    page.goto(BASE_URL)
    expect(page).to_have_title("TechCorp - Login")


@pytest.mark.login
def test_login_valid_credentials(page: Page):
    """Test successful login with valid credentials."""
    page.goto(BASE_URL)

    # Fill username - SELECTOR: #username (will break in v2 -> #user-email)
    page.fill("#username", "admin")

    # Fill password - SELECTOR: #password (will break in v2 -> #user-password)
    page.fill("#password", "password123")

    # Click login button - SELECTOR: #login-btn (will break in v2 -> .btn-signin)
    page.click("#login-btn")

    # Verify redirect to dashboard
    expect(page).to_have_url(f"{BASE_URL}/dashboard.html")


@pytest.mark.login
def test_login_invalid_password(page: Page):
    """Test login failure with wrong password shows error."""
    page.goto(BASE_URL)

    # SELECTOR: #username (will break in v2)
    page.fill("#username", "admin")

    # SELECTOR: #password (will break in v2)
    page.fill("#password", "wrongpassword")

    # SELECTOR: #login-btn (will break in v2)
    page.click("#login-btn")

    # Verify error message - SELECTOR: #error-message (will break in v2 -> #login-error)
    error = page.locator("#error-message")
    expect(error).to_be_visible()


@pytest.mark.login
@pytest.mark.validation
def test_login_empty_username(page: Page):
    """Test that submitting empty username triggers browser validation."""
    page.goto(BASE_URL)

    # Leave username empty, fill password only
    # SELECTOR: #password (will break in v2)
    page.fill("#password", "password123")

    # SELECTOR: #login-btn (will break in v2)
    page.click("#login-btn")

    # Should still be on login page (browser validation)
    expect(page).to_have_url(BASE_URL + "/")


@pytest.mark.login
@pytest.mark.validation
def test_username_field_accepts_input(page: Page):
    """Verify the username field accepts and retains typed text."""
    page.goto(BASE_URL)

    # SELECTOR: #username (will break in v2)
    page.fill("#username", "testuser")

    # SELECTOR: #username (will break in v2)
    value = page.input_value("#username")
    assert value == "testuser", f"Expected 'testuser', got '{value}'"


@pytest.mark.login
@pytest.mark.validation
def test_password_field_masks_input(page: Page):
    """Verify the password field is of type password (masked)."""
    page.goto(BASE_URL)

    # SELECTOR: #password (will break in v2)
    input_type = page.locator("#password").get_attribute("type")
    assert input_type == "password", f"Expected type='password', got '{input_type}'"


@pytest.mark.login
def test_login_button_is_visible(page: Page):
    """Verify the login button is visible and enabled."""
    page.goto(BASE_URL)

    # SELECTOR: #login-btn (will break in v2)
    btn = page.locator("#login-btn")
    expect(btn).to_be_visible()
    expect(btn).to_be_enabled()
