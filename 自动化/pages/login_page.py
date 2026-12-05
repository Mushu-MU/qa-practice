# -*- coding: utf-8 -*-
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

TIMEOUT = 20


class LoginPage:
    '''登录页 Page Object。定位全部用 data-test 属性，不依赖文案与 XPath。'''

    USER = (By.CSS_SELECTOR, '[data-test=username]')
    PWD = (By.CSS_SELECTOR, '[data-test=password]')
    BTN = (By.CSS_SELECTOR, '[data-test=login-button]')
    ERROR = (By.CSS_SELECTOR, '[data-test=error]')

    def __init__(self, driver, base_url):
        self.d = driver
        self.base_url = base_url

    def open(self):
        self.d.get(self.base_url + '/')
        WebDriverWait(self.d, TIMEOUT).until(EC.visibility_of_element_located(self.USER))
        return self

    def fill(self, user, pwd):
        for locator, value in ((self.USER, user), (self.PWD, pwd)):
            el = WebDriverWait(self.d, TIMEOUT).until(EC.element_to_be_clickable(locator))
            el.clear()
            if value:
                el.send_keys(value)
        return self

    def submit(self):
        WebDriverWait(self.d, TIMEOUT).until(EC.element_to_be_clickable(self.BTN)).click()
        return self

    def login(self, user, pwd):
        return self.fill(user, pwd).submit()

    def error_text(self, timeout=TIMEOUT):
        el = WebDriverWait(self.d, timeout).until(EC.visibility_of_element_located(self.ERROR))
        return el.text

    def error_displayed(self):
        els = self.d.find_elements(*self.ERROR)
        return bool(els) and els[0].is_displayed()