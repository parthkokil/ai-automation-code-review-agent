"""Sample test file #1 sharing duplicated login setup with test_profile.py."""

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def test_login_success(driver):
    driver.get("https://practice-shop.local/login")
    driver.find_element(By.ID, "email").send_keys("qa_user@example.com")
    driver.find_element(By.ID, "password").send_keys("SecretPass123!")
    driver.find_element(By.CSS_SELECTOR, "[data-testid='login-btn']").click()
    WebDriverWait(driver, 10).until(EC.url_contains("/dashboard"))
    assert True
