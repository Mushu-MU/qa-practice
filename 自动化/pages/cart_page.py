# -*- coding: utf-8 -*-
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

TIMEOUT = 20


class CartPage:
    '''购物车页 Page Object（W5 后续用例会用）。'''

    ITEMS = (By.CSS_SELECTOR, '[data-test=inventory-item]')
    ITEM_NAME = (By.CSS_SELECTOR, '[data-test=inventory-item-name]')
    CHECKOUT = (By.CSS_SELECTOR, '[data-test=checkout]')
    CONTINUE = (By.CSS_SELECTOR, '[data-test=continue-shopping]')

    def __init__(self, driver, base_url):
        self.d = driver
        self.base_url = base_url

    def open(self):
        self.d.get(self.base_url + '/cart.html')
        WebDriverWait(self.d, TIMEOUT).until(lambda d: '/cart.html' in d.current_url)
        return self

    def item_count(self):
        return len(self.d.find_elements(*self.ITEMS))

    def item_names(self):
        return [e.text for e in self.d.find_elements(*self.ITEM_NAME)]


    # ---- W5·D2 购物车用例需要的操作 ----
    REMOVE = (By.CSS_SELECTOR, '[data-test^=remove]')

    def cart_item_names(self):
        return self.item_names()

    def remove_all(self, attempts=3, effect_timeout=15):
        '''逐行点 Remove，直到购物车清空；返回被移除的商品名顺序。

        每次点击都验证「行数真的减少」，没减少就再点——CI 上出现过点击被丢弃（见 inventory_page._click_row_button）。
        '''
        removed = []
        while True:
            rows = self.d.find_elements(*self.ITEMS)
            if not rows:
                return removed
            name = rows[0].find_element(*self.ITEM_NAME).text
            n0 = len(rows)
            left = None
            for i in range(attempts):
                self.d.find_elements(*self.ITEMS)[0].find_element(By.CSS_SELECTOR, 'button').click()
                try:
                    WebDriverWait(self.d, effect_timeout).until(lambda d: len(d.find_elements(*self.ITEMS)) < n0)
                    left = len(self.d.find_elements(*self.ITEMS))
                    break
                except TimeoutException:
                    left = len(self.d.find_elements(*self.ITEMS))
                    continue
            if left is None or left >= n0:
                raise AssertionError('移除 [%s] 点了 %d 次都没生效：期望行数小于 %d，实际 %d' % (name, attempts, n0, left))
            removed.append(name)

    def continue_shopping(self):
        WebDriverWait(self.d, TIMEOUT).until(EC.element_to_be_clickable(self.CONTINUE)).click()
        return self

    def go_checkout(self):
        WebDriverWait(self.d, TIMEOUT).until(EC.element_to_be_clickable(self.CHECKOUT)).click()
        return self