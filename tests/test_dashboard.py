"""
Dashboard page test suite - Written for TechCorp Portal v1.

These tests run after successful login and verify dashboard functionality.
Dashboard selectors are stable between v1 and v2 (only login page changed).
"""

import pytest
from playwright.sync_api import Page, expect


BASE_URL = "http://localhost:8765"


def login(page: Page):
    """Helper: perform login and navigate to dashboard."""
    page.goto(BASE_URL)
    page.fill("#username", "admin")
    page.fill("#password", "password123")
    page.click("#login-btn")
    page.wait_for_url(f"{BASE_URL}/dashboard.html")


@pytest.mark.dashboard
def test_dashboard_page_loads(page: Page):
    """Verify dashboard loads after login."""
    login(page)
    expect(page).to_have_url(f"{BASE_URL}/dashboard.html")
    expect(page).to_have_title("TechCorp - Dashboard")


@pytest.mark.dashboard
def test_dashboard_title_visible(page: Page):
    """Verify the dashboard title element is visible."""
    login(page)
    title = page.locator("#dashboard-title")
    expect(title).to_be_visible()
    expect(title).to_contain_text("Dashboard")


@pytest.mark.dashboard
def test_test_stats_cards_visible(page: Page):
    """Verify the three stats cards are displayed."""
    login(page)
    expect(page.locator("#card-tests")).to_be_visible()
    expect(page.locator("#card-pass")).to_be_visible()
    expect(page.locator("#card-fail")).to_be_visible()


@pytest.mark.dashboard
def test_results_table_visible(page: Page):
    """Verify the test results table is visible."""
    login(page)
    table = page.locator("#test-results-table")
    expect(table).to_be_visible()


@pytest.mark.navigation
def test_logout_button_visible(page: Page):
    """Verify logout button is visible on dashboard."""
    login(page)
    logout_btn = page.locator("#logout-btn")
    expect(logout_btn).to_be_visible()


@pytest.mark.navigation
def test_logout_returns_to_login(page: Page):
    """Verify clicking logout returns user to login page."""
    login(page)
    page.click("#logout-btn")
    expect(page).to_have_url(f"{BASE_URL}/index.html")
