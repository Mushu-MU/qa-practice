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
    '''登录页 Page Object。站点给了 data-test 的一律用 data-test，不依赖文案与 XPath；
    极少数元素站内没有 data-test（如侧边栏菜单按钮），退回固定 ID，并在 inventory_page.py 里注明。'''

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

    def submit(self, attempts=2, effect_timeout=40):
        '''点登录，并验证这一次点击真的生效了。

        CI 上观测到两种「点了没反应」：①React 水合未完成时 click 是空操作（run 47466517072，008）；
        ②performance_glitch_user 主线程被卡住，副作用要 5s 以上才可见（run 47467759200，008 的重复点击把页面点成空白）。
        所以：点一次 → 等 40s 看有没有副作用（错误节点 / 离开登录页）→ 没有才补点一次。
        不做「每 5s 连点三次」——那对慢账号是二次提交。
        '''
        last_url = ''
        for i in range(attempts):
            WebDriverWait(self.d, TIMEOUT).until(EC.element_to_be_clickable(self.BTN)).click()
            last_url = self.d.current_url
            if _wait_effect(self.d, effect_timeout, lambda d: bool(d.find_elements(*self.ERROR)) or '/inventory.html' in d.current_url):
                return self
        raise AssertionError('登录按钮点击 %d 次均未生效（等 %ds 无错误提示且未跳转），最后 URL=%s' % (attempts, effect_timeout, last_url))

    def login(self, user, pwd):
        return self.fill(user, pwd).submit()

    def error_text(self, timeout=TIMEOUT):
        el = WebDriverWait(self.d, timeout).until(EC.visibility_of_element_located(self.ERROR))
        return el.text

    def error_displayed(self):
        els = self.d.find_elements(*self.ERROR)
        return bool(els) and els[0].is_displayed()