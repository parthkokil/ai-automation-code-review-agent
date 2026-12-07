"""Sample Page Object with intentional locator and wait issues (no assertions needed here)."""

import time
from selenium.webdriver.common.by import By


class LoginPage:
    EMAIL_INPUT = (By.XPATH, "/html/body/div[1]/form/input[1]")
    PASSWORD_INPUT = (By.ID, "password")
    SUBMIT_BTN = (By.CSS_SELECTOR, "[data-testid='login-btn']")

    def __init__(self, driver):
        self.driver = driver

    def submit_credentials(self, email, password):
        self.driver.find_element(*self.EMAIL_INPUT).send_keys(email)
        self.driver.find_element(*self.PASSWORD_INPUT).send_keys(password)
        self.driver.find_element(*self.SUBMIT_BTN).click()
        time.sleep(2)
