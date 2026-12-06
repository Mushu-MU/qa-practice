# -*- coding: utf-8 -*-
'''结算流程 Page Object（W5·D3）。

定位说明：与全站一致，优先用站点自带的 data-test；结算第一步的输入框是 camelCase
（firstName / lastName / postalCode），不是 id 里的 first-name / last-name（2026-12-06 探测所得，
见 _probe_checkout.py 输出），写错会一直 NoSuchElementException。
'''
import re
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from pages.clicking import click_effective

TIMEOUT = 20
AMOUNT_RE = re.compile(r'\$([0-9]+)\.([0-9]{2})')


def to_cents(text):
    '''把 "Item total: $29.99" 换成整数分 2999；不走 float，避免 0.1+0.2 的表示误差。'''
    m = AMOUNT_RE.search(text)
    assert m, '金额文本里找不到 $xx.xx：%r' % text
    return int(m.group(1)) * 100 + int(m.group(2))


class CheckoutPage:
    '''结算三步页：step-one（填信息）→ step-two（概览）→ complete（完成）。'''

    TITLE = (By.CSS_SELECTOR, '[data-test=title]')
    FIRST = (By.CSS_SELECTOR, '[data-test=firstName]')
    LAST = (By.CSS_SELECTOR, '[data-test=lastName]')
    ZIP = (By.CSS_SELECTOR, '[data-test=postalCode]')
    CONTINUE = (By.CSS_SELECTOR, '[data-test=continue]')
    CANCEL = (By.CSS_SELECTOR, '[data-test=cancel]')
    FINISH = (By.CSS_SELECTOR, '[data-test=finish]')
    ERROR = (By.CSS_SELECTOR, '[data-test=error]')
    ITEM_PRICE = (By.CSS_SELECTOR, '[data-test=inventory-item-price]')
    SUBTOTAL = (By.CSS_SELECTOR, '[data-test=subtotal-label]')
    TAX = (By.CSS_SELECTOR, '[data-test=tax-label]')
    TOTAL = (By.CSS_SELECTOR, '[data-test=total-label]')
    COMPLETE = (By.CSS_SELECTOR, '[data-test=complete-header]')
    COMPLETE_TEXT = (By.CSS_SELECTOR, '[data-test=complete-text]')
    BACK_HOME = (By.CSS_SELECTOR, '[data-test=back-to-products]')

    def __init__(self, driver, base_url):
        self.d = driver
        self.base_url = base_url

    # ---- 导航 ----
    def open_step_one(self):
        self.d.get(self.base_url + '/checkout-step-one.html')
        return self

    def wait_step(self, part, timeout=TIMEOUT):
        '''part 取 one / two / complete；只等 URL 到位，不判业务结论（真实路径：step-one / step-two / checkout-complete）。'''
        suffix = {'one': '/checkout-step-one.html', 'two': '/checkout-step-two.html',
                  'complete': '/checkout-complete.html'}[part]
        WebDriverWait(self.d, timeout).until(lambda d: suffix in d.current_url)
        return self

    def title(self):
        return WebDriverWait(self.d, TIMEOUT).until(lambda d: d.find_element(*self.TITLE).text)

    # ---- step-one ----
    def input_data_tests(self):
        return [e.get_attribute('data-test') for e in self.d.find_elements(By.CSS_SELECTOR, 'input')]

    def placeholders(self):
        return [e.get_attribute('placeholder') for e in self.d.find_elements(By.CSS_SELECTOR, 'input')]

    def continue_button_value(self):
        return self.d.find_element(*self.CONTINUE).get_attribute('value')

    def fill_info(self, first, last, zipcode):
        '''三个字段重新定位后逐个填；空串表示留空（先 clear 再判断）。'''
        for locator, value in ((self.FIRST, first), (self.LAST, last), (self.ZIP, zipcode)):
            el = WebDriverWait(self.d, TIMEOUT).until(EC.element_to_be_clickable(locator))
            el.clear()
            if value:
                el.send_keys(value)
        return self

    def submit_continue(self):
        '''点 Continue；副作用是「进 step-two」或「出现校验报错」（字段留空时本来就该报错）。'''
        def effect(d):
            return ('/checkout-step-two.html' in d.current_url) or bool(d.find_elements(*self.ERROR))
        click_effective(self.d, self.CONTINUE, effect, 'checkout continue')
        return self

    def error_text(self, timeout=TIMEOUT):
        el = WebDriverWait(self.d, timeout).until(EC.visibility_of_element_located(self.ERROR))
        return el.text

    def error_count(self):
        return len(self.d.find_elements(*self.ERROR))

    # ---- step-two ----
    def amount_raw(self):
        def read(d):
            return {k: d.find_element(by, v).text for k, (by, v) in
                    (('subtotal', self.SUBTOTAL), ('tax', self.TAX), ('total', self.TOTAL))}
        return WebDriverWait(self.d, TIMEOUT).until(read)

    def amounts(self):
        raw = self.amount_raw()
        return {'raw': raw, 'subtotal': to_cents(raw['subtotal']),
                'tax': to_cents(raw['tax']), 'total': to_cents(raw['total'])}

    def item_prices(self):
        return [to_cents(e.text) for e in self.d.find_elements(*self.ITEM_PRICE)]

    def cancel(self):
        click_effective(self.d, self.CANCEL, lambda d: '/inventory.html' in d.current_url, 'checkout cancel')
        return self

    def finish(self):
        click_effective(self.d, self.FINISH, lambda d: '/checkout-complete.html' in d.current_url,
                        'checkout finish')
        return self

    # ---- complete ----
    def complete_header(self, timeout=TIMEOUT):
        return WebDriverWait(self.d, timeout).until(lambda d: d.find_element(*self.COMPLETE).text)

    def complete_text(self):
        return self.d.find_element(*self.COMPLETE_TEXT).text

    def back_home(self):
        click_effective(self.d, self.BACK_HOME, lambda d: '/inventory.html' in d.current_url,
                        'back home')
        return self