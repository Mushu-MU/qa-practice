# -*- coding: utf-8 -*-
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

TIMEOUT = 20


class CheckoutPage:
    '''结算三步页 Page Object（W5 后续用例会用）。'''

    FIRST = (By.CSS_SELECTOR, '[data-test=first-name]')
    LAST = (By.CSS_SELECTOR, '[data-test=last-name]')
    ZIP = (By.CSS_SELECTOR, '[data-test=postal-code]')
    CONTINUE = (By.CSS_SELECTOR, '[data-test=continue]')
    FINISH = (By.CSS_SELECTOR, '[data-test=finish]')
    COMPLETE = (By.CSS_SELECTOR, '[data-test=complete-header]')
    ERROR = (By.CSS_SELECTOR, '[data-test=error]')

    def __init__(self, driver, base_url):
        self.d = driver
        self.base_url = base_url

    def fill_info(self, first, last, zipcode):
        for locator, value in ((self.FIRST, first), (self.LAST, last), (self.ZIP, zipcode)):
            el = WebDriverWait(self.d, TIMEOUT).until(EC.element_to_be_clickable(locator))
            el.clear()
            if value:
                el.send_keys(value)
        return self

    def continue_to_overview(self):
        WebDriverWait(self.d, TIMEOUT).until(EC.element_to_be_clickable(self.CONTINUE)).click()
        return self

    def finish(self):
        WebDriverWait(self.d, TIMEOUT).until(EC.element_to_be_clickable(self.FINISH)).click()
        return self

    def error_text(self, timeout=TIMEOUT):
        el = WebDriverWait(self.d, timeout).until(EC.visibility_of_element_located(self.ERROR))
        return el.text