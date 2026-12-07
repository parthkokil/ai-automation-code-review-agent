"""Sample practice test file with intentional automation issues for learning."""

import time
from selenium.webdriver.common.by import By


def test_user_login(driver):
    driver.get("https://practice-shop.local/login")
    driver.find_element(By.XPATH, "/html/body/div[1]/div[2]/form/input[1]").send_keys("qa_user@example.com")
    driver.find_element(By.XPATH, "//div[3]/div[2]/input").send_keys("SecretPass123!")
    driver.find_element(By.XPATH, "//div[3]/div[3]/button").click()
    time.sleep(5)
    assert True


def test_open_orders_after_login(driver):
    driver.get("https://practice-shop.local/login")
    driver.find_element(By.XPATH, "/html/body/div[1]/div[2]/form/input[1]").send_keys("qa_user@example.com")
    driver.find_element(By.XPATH, "//div[3]/div[2]/input").send_keys("SecretPass123!")
    driver.find_element(By.XPATH, "//div[3]/div[3]/button").click()
    time.sleep(3)
    driver.find_element(By.ID, "orders-tab").click()
