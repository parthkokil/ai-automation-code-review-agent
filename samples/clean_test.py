"""Sample clean practice test file with no automation issues."""

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def login_user(driver, base_url, username, password):
    driver.get(f"{base_url}/login")
    wait = WebDriverWait(driver, 10)
    wait.until(EC.visibility_of_element_located((By.ID, "email"))).send_keys(username)
    wait.until(EC.visibility_of_element_located((By.ID, "password"))).send_keys(password)
    wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "[data-testid='login-submit']"))).click()


def test_user_login_displays_dashboard(driver, base_url, test_credentials):
    login_user(
        driver,
        base_url,
        test_credentials["username"],
        test_credentials["password"],
    )
    heading = WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, "[data-testid='dashboard-title']"))
    )
    assert "Dashboard" in heading.text
