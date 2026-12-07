"""PyTest fixtures for the sample Hybrid framework."""

import os
import pytest
from selenium import webdriver


@pytest.fixture
def base_url():
    return os.getenv("BASE_URL", "https://practice-shop.local")


@pytest.fixture
def driver():
    browser = webdriver.Chrome()
    yield browser
    browser.quit()
