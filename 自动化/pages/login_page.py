# -*- coding: utf-8 -*-
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

TIMEOUT = 20


def _wait_effect(driver, timeout, predicate):
    '''等副作用出现；超时不算失败，返回 False 交给调用方决定重试。'''
    try:
        WebDriverWait(driver, timeout).until(predicate)
        return True
    except TimeoutException:
        return False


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

    def submit(self, attempts=3):
        '''点登录，并验证这一次点击真的生效了。

        CI 首轮实测（run 47466517072）：元素已 displayed+enabled、React 还没水合完成时，
        click 会成为空操作——表单原样停着，既不报错也不跳转。所以这里不假设「点一次必生效」：
        点完等效果（出现错误节点 或 离开登录页），没效果就再点，最多 attempts 次。
        '''
        last_url = ''
        for _ in range(attempts):
            WebDriverWait(self.d, TIMEOUT).until(EC.element_to_be_clickable(self.BTN)).click()
            last_url = self.d.current_url
            if _wait_effect(self.d, 5, lambda d: bool(d.find_elements(*self.ERROR)) or '/inventory.html' in d.current_url):
                return self
        raise AssertionError('登录按钮点击 %d 次均未生效（无错误提示且未跳转），最后 URL=%s' % (attempts, last_url))

    def login(self, user, pwd):
        return self.fill(user, pwd).submit()

    def error_text(self, timeout=TIMEOUT):
        el = WebDriverWait(self.d, timeout).until(EC.visibility_of_element_located(self.ERROR))
        return el.text

    def error_displayed(self):
        els = self.d.find_elements(*self.ERROR)
        return bool(els) and els[0].is_displayed()