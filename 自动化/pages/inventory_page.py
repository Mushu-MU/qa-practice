# -*- coding: utf-8 -*-
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

TIMEOUT = 20


class InventoryPage:
    '''商品列表页 Page Object（data-test 定位）。'''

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

    def logout(self):
        self.d.find_element(*self.MENU).click()
        WebDriverWait(self.d, TIMEOUT).until(EC.element_to_be_clickable(self.LOGOUT)).click()
        WebDriverWait(self.d, TIMEOUT).until(lambda d: d.current_url.rstrip('/') == self.base_url)
        return self