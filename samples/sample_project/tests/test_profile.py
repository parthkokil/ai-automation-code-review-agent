"""Sample test file #2 repeating the exact same login steps as test_login.py."""

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def test_profile_heading_visible(driver):
    driver.get("https://practice-shop.local/login")
    driver.find_element(By.ID, "email").send_keys("qa_user@example.com")
    driver.find_element(By.ID, "password").send_keys("SecretPass123!")
    driver.find_element(By.CSS_SELECTOR, "[data-testid='login-btn']").click()
    WebDriverWait(driver, 10).until(EC.url_contains("/dashboard"))
    heading = WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.ID, "profile-heading"))
    )
    assert "Profile" in heading.text
