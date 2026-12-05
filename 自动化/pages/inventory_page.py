# -*- coding: utf-8 -*-
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

TIMEOUT = 20


class InventoryPage:
    '''商品列表页 Page Object。除 MENU 外全部用 data-test 定位。

    MENU 是整站唯一没有 data-test 的元素（React 侧边栏由 #react-burger-menu-btn 触发，站点未挂
    data-test 属性），这里退回固定 ID——这是「站点没给 data-test」的例外，不是定位纪律的破绽。
    '''

    ITEMS = (By.CSS_SELECTOR, '[data-test=inventory-item]')
    ITEM_NAME = (By.CSS_SELECTOR, '[data-test=inventory-item-name]')
    CART_LINK = (By.CSS_SELECTOR, '[data-test=shopping-cart-link]')
    BADGE = (By.CSS_SELECTOR, '[data-test=shopping-cart-badge]')
    SORT = (By.CSS_SELECTOR, '[data-test=product-sort-container]')
    MENU = (By.ID, 'react-burger-menu-btn')
    LOGOUT = (By.CSS_SELECTOR, '[data-test=logout-sidebar-link]')
    TITLE = (By.CSS_SELECTOR, '[data-test=title]')

    def __init__(self, driver, base_url):
        self.d = driver
        self.base_url = base_url

    def wait_loaded(self):
        WebDriverWait(self.d, TIMEOUT).until(lambda d: '/inventory.html' in d.current_url)
        WebDriverWait(self.d, TIMEOUT).until(EC.presence_of_element_located(self.ITEMS))
        return self

    def item_count(self):
        return len(self.d.find_elements(*self.ITEMS))

    def item_names(self):
        return [e.text for e in self.d.find_elements(*self.ITEM_NAME)]

    def first_item_name(self):
        return self.d.find_elements(*self.ITEM_NAME)[0].text

    def cart_rect(self):
        r = self.d.find_element(*self.CART_LINK).rect
        return {'x': r['x'], 'y': r['y'], 'w': r['width'], 'h': r['height']}

    def logout(self, attempts=3):
        '''退出登录，并验证真的回到了登录页。

        CI 首轮实测（run 47466517072）：菜单按钮点下去、侧边栏开出来，Logout 的点击却可能在水合前
        被丢弃——URL 一直停在 /inventory.html。所以点完要验效果，没效果重试；侧边栏已开时不再点菜单
        （再点一次是收起，会把 Logout 藏起来）。
        '''
        for _ in range(attempts):
            if not self._sidebar_open():
                self.d.find_element(*self.MENU).click()
                WebDriverWait(self.d, TIMEOUT).until(EC.visibility_of_element_located(self.LOGOUT))
            WebDriverWait(self.d, TIMEOUT).until(EC.element_to_be_clickable(self.LOGOUT)).click()
            try:
                WebDriverWait(self.d, 20).until(lambda d: d.current_url.rstrip('/') == self.base_url)
                return self
            except TimeoutException:
                continue
        raise AssertionError('连续 %d 次退出登录都没回到登录页，当前 URL=%s' % (attempts, self.d.current_url))

    def _sidebar_open(self):
        els = self.d.find_elements(*self.LOGOUT)
        return bool(els) and els[0].is_displayed()