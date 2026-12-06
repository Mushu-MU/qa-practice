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
from selenium.common.exceptions import TimeoutException
from pages.clicking import click_effective

TIMEOUT = 20
AMOUNT_RE = re.compile(r'\$([0-9]+)\.([0-9]{2})')
# React 受控输入必须走原型上的 value setter 并派发 input 事件，直接赋值 el.value 会被 React 覆盖回去
JS_SET_VALUE = '''
const el = arguments[0], v = arguments[1];
const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
setter.call(el, v);
el.dispatchEvent(new Event('input', {bubbles: true}));
'''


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
        '''等 URL 进到 part 那一步；超时抛**带实际状态**的 AssertionError，不给空消息的 TimeoutException。

        为什么要自己包一层：run 47607866637 里 014 在 wait_step('two') 上只得到
        `selenium.common.exceptions.TimeoutException: Message:`，既没有期望/实际，也看不出是
        「没跳转」还是「字段没填上导致校验没过」。这里把 URL、页面报错、输入框当前值一起写进失败信息。
        '''
        suffix = {'one': '/checkout-step-one.html', 'two': '/checkout-step-two.html',
                  'complete': '/checkout-complete.html'}[part]
        try:
            WebDriverWait(self.d, timeout).until(lambda d: suffix in d.current_url)
        except TimeoutException:
            errors = [e.text for e in self.d.find_elements(*self.ERROR)]
            raise AssertionError('期望进到 %s（URL 含 %s），等了 %d 秒实际停在 %s；页面报错=%r；输入框值=%s'
                                 % (part, suffix, timeout, self.d.current_url, errors, self.input_values()))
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

    def input_values(self):
        '''读回三个输入框当前值；字段不在页面上时值为 None（不抛异常，供失败信息用）。'''
        return {name: self._value(locator)
                for name, locator in (('firstName', self.FIRST), ('lastName', self.LAST),
                                      ('postalCode', self.ZIP))}

    def _value(self, locator):
        els = self.d.find_elements(*locator)
        return els[0].get_attribute('value') if els else None

    def fill_info(self, first, last, zipcode, verify=True, ensure_delivered=False):
        '''三个字段重新定位后逐个填；空串表示留空（先 clear 再判断）。

        verify=True 时读回校验，不符就重填一次，仍不符抛带实际值的 AssertionError——CI 上除了点击，
        `send_keys` 也可能被输入层吞掉，不校验的话失败会以「跳转超时」的形式出现（见 wait_step 注释）。
        verify=False 留给 problem_user 那条用例：DEF-S1-03 的现象就是站点写入不全，要由用例自己读回收敛。
        ensure_delivered=True 只与 verify=False 搭配：读回后发现三个框**一个字符都没进去**时，说明这一轮
        键盘输入被输入层整层吞了（不是站点写入不全），此时改用 DOM 层写值再交给用例观察——否则会把
        「输入层问题」误记成 DEF-S1-03 的观测（run 47613066799 的 013 就是这样变成三个全空的）。
        只写进去一部分（DEF-S1-03 的真实形态）时不动，仍由用例自己判定。
        '''
        want = [('firstName', self.FIRST, first), ('lastName', self.LAST, last), ('postalCode', self.ZIP, zipcode)]
        expected = {name: value for name, _, value in want}
        if not verify:  # 只负责把值送进去，写没写全由用例自己判（problem_user / DEF-S1-03）
            self._type_real(want)
            if ensure_delivered and not any(self.input_values().values()):
                for _, locator, value in want:
                    el = WebDriverWait(self.d, TIMEOUT).until(EC.presence_of_element_located(locator))
                    self.d.execute_script(JS_SET_VALUE, el, value)
                print('TYPEFALLBACK[checkout fill_info] 真实 send_keys 一个字符都没进去（输入层吞输入），'
                      '改用 DOM 层写值后再由用例观察站点行为')
            return self
        for _ in range(2):  # 真实输入最多试两次，每次读回校验
            self._type_real(want)
            if self.input_values() == expected:
                return self
        for _, locator, value in want:  # 两次都被吞，才在 DOM 层写值（与点击回退同一个机制，见 clicking.py）
            el = WebDriverWait(self.d, TIMEOUT).until(EC.presence_of_element_located(locator))
            self.d.execute_script(JS_SET_VALUE, el, value)
        if self.input_values() == expected:
            print('TYPEFALLBACK[checkout fill_info] 真实 send_keys 2 次都没写进去，改用 DOM 层写值'
                  '（期望 %s）' % expected)
            return self
        raise AssertionError('填表后读回的值不符：期望 %s，实际 %s（send_keys 被吞或站点写入不全）'
                             % (expected, self.input_values()))

    def _type_real(self, want):
        '''用真实键盘输入逐个填；空串表示留空（clear 之后不 send_keys）。'''
        for _, locator, value in want:
            el = WebDriverWait(self.d, TIMEOUT).until(EC.element_to_be_clickable(locator))
            el.clear()
            if value:
                el.send_keys(value)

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