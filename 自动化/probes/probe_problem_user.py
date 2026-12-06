# -*- coding: utf-8 -*-
"""DEF-S1-03 复现探针：problem_user 结算表单「写入不全」和输入方式有没有关系。

三种写法各跑一遍，对照组 standard_user，实验组 problem_user：
  A fast   —— 每字段一次 send_keys（瞬间敲完）
  B slow   —— 每字符间隔 0.4 秒，并记录 firstName 的逐字符输入轨迹
  C setter —— HTMLInputElement.prototype 的 value setter + input 事件，绕开键盘

结果落 证据/W5D3/probe-problem-user.json，结论写进 缺陷报告-W5.md 2.5 节。
只读探针：不下单、不改站点数据，用完 quit。"""
import json
import os
import sys
import time

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pages.cart_page import CartPage  # noqa: E402
from pages.checkout_page import CheckoutPage  # noqa: E402
from pages.inventory_page import InventoryPage  # noqa: E402
from pages.login_page import LoginPage  # noqa: E402

BASE = os.environ.get('BASE_URL', 'https://www.saucedemo.com')
DRIVER = os.environ.get('CHROMEDRIVER', r'D:/tools/chromedriver/chromedriver-win64/chromedriver.exe')
PWD = 'secret_sauce'
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SET_VALUE_JS = '''
var el = arguments[0], v = arguments[1];
var setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
setter.call(el, v);
el.dispatchEvent(new Event('input', {bubbles: true}));
el.dispatchEvent(new Event('change', {bubbles: true}));
return el.value;
'''

FIELDS = (('firstName', 'Zhang', 'zhang'), ('lastName', 'San', 'San'), ('postalCode', '100000', '100000'))


def build():
    o = Options()
    o.add_argument('--headless=new')
    o.add_argument('--window-size=1426,900')
    o.add_argument('--disable-gpu')
    o.add_argument('--no-sandbox')
    o.add_argument('--lang=zh-CN')
    d = webdriver.Chrome(service=Service(DRIVER), options=o)
    d.set_window_size(1426, 900)
    return d


def to_step_one(d, user):
    LoginPage(d, BASE).open().login(user, PWD)
    inv = InventoryPage(d, BASE).wait_loaded()
    for name in ('Sauce Labs Backpack', 'Sauce Labs Bike Light'):
        inv.add_to_cart_by_name(name)
    CartPage(d, BASE).open().go_checkout()
    return CheckoutPage(d, BASE).wait_step('one')


def field(cp, key):
    return cp.d.find_element('css selector', '[data-test=%s]' % key)


def fast(cp):
    cp.fill_info('Zhang', 'San', '100000', verify=False)
    time.sleep(1.0)
    return cp.input_values()


def slow(cp):
    trace = []
    for key, want, _ in FIELDS:
        el = field(cp, key)
        el.clear()
        for ch in want:
            el.send_keys(ch)
            time.sleep(0.4)
            if key == 'firstName':
                trace.append(cp.input_values()[key])
    return {'values': cp.input_values(), 'first_name_trace': trace}


def setter(cp):
    for key, _, want in FIELDS:
        cp.d.execute_script(SET_VALUE_JS, field(cp, key), want)
    time.sleep(1.0)
    return cp.input_values()


def main():
    out = {}
    for user in ('standard_user', 'problem_user'):
        per = {}
        for label, fn in (('fast', fast), ('slow', slow), ('setter', setter)):
            d = build()
            try:
                per[label] = fn(to_step_one(d, user))
            finally:
                d.quit()
        out[user] = per
        print(user, json.dumps(per, ensure_ascii=False, sort_keys=True))
    path = os.path.join(ROOT, '证据', 'W5D3', 'probe-problem-user.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2, sort_keys=True)
    print('written', path)


if __name__ == '__main__':
    main()