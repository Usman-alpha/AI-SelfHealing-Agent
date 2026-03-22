"""
Pytest configuration for the self-healing test suite demo.
"""

import pytest
import subprocess
import sys
import os
import time

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DEMO_PORT = int(os.getenv("DEMO_PORT", "8765"))
BASE_URL = f"http://localhost:{DEMO_PORT}"

_server_process = None


def pytest_configure(config):
    """Register custom markers."""
    config.addinivalue_line("markers", "login: Login page tests")
    config.addinivalue_line("markers", "dashboard: Dashboard tests")
    config.addinivalue_line("markers", "navigation: Navigation tests")
    config.addinivalue_line("markers", "validation: Form validation tests")


@pytest.fixture(scope="session")
def base_url():
    return BASE_URL


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    return {
        **browser_context_args,
        "viewport": {"width": 1280, "height": 720},
    }
