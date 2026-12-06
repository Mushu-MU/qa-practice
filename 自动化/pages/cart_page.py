# -*- coding: utf-8 -*-
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from pages.clicking import click_effective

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

    def remove_all(self, attempts=2, effect_timeout=15):
        '''逐行点 Remove 直到清空，返回被移除的商品名顺序；每次点击都验证「行数真的减少」。

        真实点击无效时回退 DOM click，原因与证据见 inventory_page._click_row_button 的 docstring
        （CI 上真实鼠标/键盘输入会被吞，DOM click 正常）。
        '''
        removed = []
        while True:
            rows = self.d.find_elements(*self.ITEMS)
            if not rows:
                return removed
            name = rows[0].find_element(*self.ITEM_NAME).text
            n0 = len(rows)
            for i in range(attempts):
                self.d.find_elements(*self.ITEMS)[0].find_element(By.CSS_SELECTOR, 'button').click()
                if self._wait_rows_below(n0, 4):
                    break
            if not self._wait_rows_below(n0, 0):
                self.d.execute_script('arguments[0].click()',
                                      self.d.find_elements(*self.ITEMS)[0].find_element(By.CSS_SELECTOR, 'button'))
                if self._wait_rows_below(n0, effect_timeout):
                    print('CLICKFALLBACK[cart remove %s] 真实点击 %d 次无副作用，改用 DOM click' % (name, attempts))
                else:
                    raise AssertionError('移除 [%s] 真实点击 %d 次 + DOM click 1 次都没生效：期望行数小于 %d，实际 %d'
                                         % (name, attempts, n0, len(self.d.find_elements(*self.ITEMS))))
            removed.append(name)

    def _wait_rows_below(self, n0, timeout):
        '''等购物车行数小于 n0；timeout=0 时只判当前状态。'''
        if timeout == 0:
            return len(self.d.find_elements(*self.ITEMS)) < n0
        try:
            WebDriverWait(self.d, timeout).until(lambda d: len(d.find_elements(*self.ITEMS)) < n0)
            return True
        except TimeoutException:
            return False

    def has_continue_shopping(self):
        '''空购物车也应保留的返回入口；测试只调方法，不去碰页面对象的 driver。'''
        return bool(self.d.find_elements(*self.CONTINUE))

    def continue_shopping(self):
        WebDriverWait(self.d, TIMEOUT).until(EC.element_to_be_clickable(self.CONTINUE)).click()
        return self

    def go_checkout(self):
        '''点 Checkout 进结算第一步；真实点击被吞时回退 DOM click（见 pages/clicking.py）。'''
        click_effective(self.d, self.CHECKOUT, lambda d: '/checkout-step-one.html' in d.current_url,
                        'cart checkout')
        return self