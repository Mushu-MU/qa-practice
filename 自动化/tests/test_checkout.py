# -*- coding: utf-8 -*-
'''W2 的 12 条手工结算用例（SW-CHECKOUT-001~012）逐条翻译成自动化，另加两条账号全链路。

纪律（沿用 W5·D1/D2 修正后的写法）：
  1. 不写 time.sleep；等待只用于「等元素/等路由/等状态稳定」，绝不「先等某状态成立、再断言该状态成立」；
  2. 每例先取快照（路径、字段、金额字符串、角标、localStorage），再逐条断言，失败信息带期望值与实际值；
  3. 金额一律换算成整数分比较，不比字符串、不做浮点加法；
  4. 需要另一个干净会话时用 driver_factory 新开 driver。
'''
import time

import pytest
from selenium.webdriver.support.ui import WebDriverWait

from pages.login_page import LoginPage
from pages.inventory_page import InventoryPage
from pages.cart_page import CartPage
from pages.checkout_page import CheckoutPage

PWD = 'secret_sauce'
ONE = ('Sauce Labs Backpack',)
SIX = ('Sauce Labs Backpack', 'Sauce Labs Bike Light', 'Sauce Labs Bolt T-Shirt',
       'Sauce Labs Fleece Jacket', 'Sauce Labs Onesie', 'Test.allTheThings() T-Shirt (Red)')
# W2·D3 007/008 反推并交叉验证过的税率：8%（见 执行记录-saucedemo结算流程.md §2）
RATE = 0.08


def login_inv(driver, base_url, user='standard_user'):
    LoginPage(driver, base_url).open().login(user, PWD)
    return InventoryPage(driver, base_url).wait_loaded()


def cart_with(driver, base_url, names, user='standard_user'):
    inv = login_inv(driver, base_url, user)
    for name in names:
        inv.add_to_cart_by_name(name)
    return inv, CartPage(driver, base_url).open()


def to_step_one(driver, base_url, names=ONE, user='standard_user'):
    inv, cart = cart_with(driver, base_url, names, user)
    cart.go_checkout()
    return inv, cart, CheckoutPage(driver, base_url).wait_step('one')


def to_overview(driver, base_url, names=ONE, user='standard_user'):
    inv, cart, cp = to_step_one(driver, base_url, names, user)
    cp.fill_info('Zhang', 'San', '100000').submit_continue()
    cp.wait_step('two')
    return cp


def wait_error_or_nav(driver, cp, timeout=10):
    '''等「报错出现」或「跳到 step-two」这两种结局之一出现（结构层等待，不判对错）。'''
    WebDriverWait(driver, timeout).until(lambda d: cp.error_count() > 0 or 'checkout-step-two' in d.current_url)


def test_001_checkout_entry_and_form(driver, base_url):
    '''SW-CHECKOUT-001 购物车 Checkout 入口跳转与表单字段'''
    inv, cart, cp = to_step_one(driver, base_url)
    title = cp.title()
    fields = cp.input_data_tests()
    holders = cp.placeholders()
    button = cp.continue_button_value()
    print('SW-CHECKOUT-001 title=%s inputs=%s placeholders=%s continue=%s' % (title, fields, holders, button))
    assert '/checkout-step-one.html' in driver.current_url, '点 Checkout 后应跳 step-one，实际 %s' % driver.current_url
    assert title == 'Checkout: Your Information', '页面标题 期望 Checkout: Your Information，实际 %r' % title
    assert fields == ['firstName', 'lastName', 'postalCode', 'continue'], ('表单字段 期望 [firstName, lastName, postalCode, continue]，实际 %s' % fields)
    assert holders[:3] == ['First Name', 'Last Name', 'Zip/Postal Code'], ('三个输入框占位符 期望 [First Name, Last Name, Zip/Postal Code]，实际 %s' % holders[:3])
    assert button == 'Continue', 'Continue 按钮文案 期望 Continue，实际 %r' % button


def test_002_first_name_required(driver, base_url):
    '''SW-CHECKOUT-002 First Name 为空时停留在 step-one 并报 Error: First Name is required'''
    inv, cart, cp = to_step_one(driver, base_url)
    cp.fill_info('', 'San', '100000').submit_continue()
    wait_error_or_nav(driver, cp)
    msg = cp.error_text()
    assert '/checkout-step-one.html' in driver.current_url, 'First Name 为空应被拦在 step-one，实际跳到 %s' % driver.current_url
    assert msg == 'Error: First Name is required', '错误文案 期望 Error: First Name is required，实际 %r' % msg


def test_003_last_name_required(driver, base_url):
    '''SW-CHECKOUT-003 Last Name 为空时停留在 step-one 并报 Error: Last Name is required'''
    inv, cart, cp = to_step_one(driver, base_url)
    cp.fill_info('Zhang', '', '100000').submit_continue()
    wait_error_or_nav(driver, cp)
    msg = cp.error_text()
    assert '/checkout-step-one.html' in driver.current_url, 'Last Name 为空应被拦在 step-one，实际跳到 %s' % driver.current_url
    assert msg == 'Error: Last Name is required', '错误文案 期望 Error: Last Name is required，实际 %r' % msg


def test_004_postal_code_required(driver, base_url):
    '''SW-CHECKOUT-004 Postal Code 为空时停留在 step-one 并报 Error: Postal Code is required'''
    inv, cart, cp = to_step_one(driver, base_url)
    cp.fill_info('Zhang', 'San', '').submit_continue()
    wait_error_or_nav(driver, cp)
    msg = cp.error_text()
    assert '/checkout-step-one.html' in driver.current_url, 'Postal Code 为空应被拦在 step-one，实际跳到 %s' % driver.current_url
    assert msg == 'Error: Postal Code is required', '错误文案 期望 Error: Postal Code is required，实际 %r' % msg


def test_005_only_first_error_when_all_empty(driver, base_url):
    '''SW-CHECKOUT-005 三项全空只报第一个错误（First Name），不叠加三条'''
    inv, cart, cp = to_step_one(driver, base_url)
    cp.fill_info('', '', '').submit_continue()
    wait_error_or_nav(driver, cp)
    n = cp.error_count()
    msg = cp.error_text()
    assert '/checkout-step-one.html' in driver.current_url, '三项全空应被拦在 step-one，实际 %s' % driver.current_url
    assert n == 1, '[data-test=error] 节点数 期望 1，实际 %d（叠加多条即错误）' % n
    assert msg == 'Error: First Name is required', '唯一一条错误应指向 First Name，期望 Error: First Name is required，实际 %r' % msg


def test_006_valid_info_goes_to_overview(driver, base_url):
    '''SW-CHECKOUT-006 合法输入 Zhang/San/100000 可进入 /checkout-step-two.html'''
    inv, cart, cp = to_step_one(driver, base_url)
    cp.fill_info('Zhang', 'San', '100000').submit_continue()
    cp.wait_step('two')
    assert '/checkout-step-two.html' in driver.current_url, '合法输入应进概览页，实际 %s' % driver.current_url
    assert cp.error_count() == 0, '合法输入不应出现错误条，实际 [data-test=error] %d 个' % cp.error_count()


def test_007_one_item_amounts_in_cents(driver, base_url):
    '''SW-CHECKOUT-007 1 件商品的 Σ单价 == Item total，且 Item total + Tax == Total（整数分）'''
    cp = to_overview(driver, base_url, ONE)
    m = cp.amounts()
    unit = cp.item_prices()
    print('SW-CHECKOUT-007 raw=%s cents=%s unit=%s' % (m['raw'], {k: m[k] for k in ('subtotal', 'tax', 'total')}, unit))
    assert len(unit) == 1, '概览页商品行数 期望 1，实际 %d' % len(unit)
    assert sum(unit) == m['subtotal'], 'Σ单价 期望 %d 分，实际 Item total %d 分' % (sum(unit), m['subtotal'])
    assert m['subtotal'] + m['tax'] == m['total'], 'Item total + Tax 期望 %d 分，实际 Total %d 分' % (m['subtotal'] + m['tax'], m['total'])
    assert m['tax'] > 0, '税额应为正数，实际 %d 分' % m['tax']
    assert round(m['tax'] / m['subtotal'], 6) > 0, '税率反推应大于 0，实际 %r' % (m['tax'] / m['subtotal'])


def test_008_six_items_amounts_and_tax_rate(driver, base_url):
    '''SW-CHECKOUT-008 6 件商品 Σ单价 == Item total，Total 相等，且 Tax == round(Item total × 8%)'''
    cp = to_overview(driver, base_url, SIX)
    m = cp.amounts()
    unit = cp.item_prices()
    rate = round(m['tax'] / m['subtotal'], 6)
    expected_tax = round(m['subtotal'] * RATE)
    print('SW-CHECKOUT-008 raw=%s unit=%s rate=%.6f expected_tax=%d' % (m['raw'], unit, rate, expected_tax))
    assert len(unit) == 6, '概览页商品行数 期望 6，实际 %d' % len(unit)
    assert sum(unit) == m['subtotal'], 'Σ单价 期望 %d 分，实际 Item total %d 分' % (sum(unit), m['subtotal'])
    assert m['subtotal'] + m['tax'] == m['total'], 'Item total + Tax 期望 %d 分，实际 Total %d 分' % (m['subtotal'] + m['tax'], m['total'])
    assert abs(rate - RATE) < 0.0005, '反推税率 期望约 %.4f，实际 %.6f' % (RATE, rate)
    assert m['tax'] == expected_tax, 'Tax 期望 round(%d 分 × 8%%) = %d 分，实际 %d 分' % (m['subtotal'], expected_tax, m['tax'])


def test_009_cancel_returns_and_keeps_cart(driver, base_url):
    '''SW-CHECKOUT-009 概览页 Cancel 回 /inventory.html，角标与商品数不变'''
    inv = login_inv(driver, base_url)
    for name in SIX:
        inv.add_to_cart_by_name(name)
    cart = CartPage(driver, base_url).open()
    cart.go_checkout()
    cp = CheckoutPage(driver, base_url).wait_step('one')
    cp.fill_info('Zhang', 'San', '100000').submit_continue()
    cp.wait_step('two')
    before_badge = inv.badge_count()
    before_items = cp.item_prices()
    cp.cancel()
    WebDriverWait(driver, 20).until(lambda d: '/inventory.html' in d.current_url)
    after_badge = inv.badge_count()
    after_rows = inv.remove_buttons_count()
    assert before_badge == 6, '取消前角标 期望 6，实际 %d' % before_badge
    assert len(before_items) == 6, '取消前概览页商品行数 期望 6，实际 %d' % len(before_items)
    assert '/inventory.html' in driver.current_url, 'Cancel 后应回商品列表，实际 %s' % driver.current_url
    assert after_badge == before_badge, 'Cancel 不应清空购物车：角标 期望仍为 %d，实际 %d' % (before_badge, after_badge)
    assert after_rows == 6, 'Cancel 后 6 个 Remove 按钮应仍在，实际 %d 个' % after_rows


def test_010_empty_cart_checkout_is_blocked(driver, base_url):
    '''SW-CHECKOUT-010 空购物车直接访问 /checkout-step-one.html 应被拦截（W2 手工判失败：DEF-S1-02）'''
    login_inv(driver, base_url)
    cart = CartPage(driver, base_url).open()
    items = cart.item_count()
    cp = CheckoutPage(driver, base_url)
    cp.open_step_one()
    # 先等 3 秒观察是否被重定向回 /cart.html（等不到就说明没拦）
    redirected = False
    try:
        WebDriverWait(driver, 3).until(lambda d: '/cart.html' in d.current_url)
        redirected = True
    except Exception:
        redirected = False
    url_one = driver.current_url
    form_present = bool(driver.find_elements(*cp.FIRST))
    # 不管拦没拦，都把「能不能一路点到完成页」测完，用于写清实际影响
    reached, url_two, money, url_done, done_text = None, None, None, None, None
    if form_present:
        cp.fill_info('Zhang', 'San', '100000').submit_continue()
        WebDriverWait(driver, 10).until(lambda d: 'checkout-step-two' in d.current_url or cp.error_count() > 0)
        if 'checkout-step-two' in driver.current_url:
            reached = True
            url_two = driver.current_url
            money = cp.amount_raw()
            cp.finish()
            WebDriverWait(driver, 10).until(lambda d: 'checkout-complete' in d.current_url or 'checkout-step-two' in d.current_url)
            url_done = driver.current_url
            done_text = cp.complete_header(timeout=3) if 'checkout-complete' in driver.current_url else ''
    print('SW-CHECKOUT-010 cart_items=%d redirected=%s url_one=%s form=%s two=%s money=%s done=%s done_text=%r'
          % (items, redirected, url_one, form_present, url_two, money, url_done, done_text))
    assert items == 0, '前置条件：购物车应为空，实际 %d 件' % items
    assert redirected or not form_present, (
        'SW-CHECKOUT-010 期望：空车访问结算入口应被拒绝（重定向回 /cart.html 或结算按钮不可用）；'
        '实际：未被拦截，结算表单照常渲染（%s），并一路走到 %s（概览页金额 %s，完成页文案 %r）。'
        '该现象与 W2 手工执行一致，即 DEF-S1-02（空车可下单）。' % (url_one, url_done, money, done_text))


def test_011_finish_complete_then_cart_cleared(driver, base_url):
    '''SW-CHECKOUT-011 Finish 后到完成页、Back Home 回列表、购物车清空'''
    cp = to_overview(driver, base_url, ONE)
    cp.finish()
    cp.wait_step('complete')
    header = cp.complete_header()
    text = cp.complete_text()
    cp.back_home()
    WebDriverWait(driver, 20).until(lambda d: '/inventory.html' in d.current_url)
    inv = InventoryPage(driver, base_url).wait_loaded()
    badge = inv.badge_count()
    removes = inv.remove_buttons_count()
    stored = driver.execute_script('return window.localStorage.getItem("cart-contents")')
    print('SW-CHECKOUT-011 header=%r text=%r badge=%d removes=%d cart=%r' % (header, text, badge, removes, stored))
    assert header == 'Thank you for your order!', '完成页标题 期望 Thank you for your order!，实际 %r' % header
    expected_text = 'Your order has been dispatched, and will arrive just as fast as the pony can get there!'
    assert text == expected_text, '完成页说明文案 期望 %r，实际 %r' % (expected_text, text)
    assert '/inventory.html' in driver.current_url, 'Back Home 后应回商品列表，实际 %s' % driver.current_url
    assert badge == 0, '下单完成后角标 期望消失（读数 0），实际 %d' % badge
    assert removes == 0, '下单完成后不应还有 Remove 按钮，实际 %d 个' % removes
    assert stored is None, '下单完成后 localStorage 的 cart-contents 应被删除，实际 %r' % stored


def test_012_refresh_overview_keeps_state(driver, base_url):
    '''SW-CHECKOUT-012 概览页刷新后仍在 step-two，三项金额字符串完全不变'''
    cp = to_overview(driver, base_url, ONE)
    before_path = driver.current_url
    before = cp.amount_raw()
    driver.refresh()
    cp.wait_step('two')
    after_path = driver.current_url
    after = cp.amount_raw()
    print('SW-CHECKOUT-012 before=%s after=%s' % (before, after))
    assert '/checkout-step-two.html' in before_path, '刷新前应在概览页，实际 %s' % before_path
    assert '/checkout-step-two.html' in after_path, '刷新后应仍在概览页，实际 %s' % after_path
    assert after == before, '刷新前后三项金额 期望完全一致，实际 刷新前 %s / 刷新后 %s' % (before, after)


def test_013_problem_user_full_chain(driver, base_url):
    '''SW-CHECKOUT-011 附加：problem_user 全链路（结果：结算表单写不全，链路口子在 step-one，DEF-S1-03）'''
    inv = login_inv(driver, base_url, 'problem_user')
    for name in ('Sauce Labs Backpack', 'Sauce Labs Bike Light'):
        inv.add_to_cart_by_name(name)
    cart = CartPage(driver, base_url).open()
    assert cart.item_count() == 2, 'problem_user 加购 2 件后购物车行数 期望 2，实际 %d' % cart.item_count()
    cart.go_checkout()
    cp = CheckoutPage(driver, base_url).wait_step('one')
    cp.fill_info('Zhang', 'San', '100000', verify=False, ensure_delivered=True)  # DEF-S1-03 要自己读回收敛，不由页面对象先报错
    vals = {k: driver.find_element(*loc).get_attribute('value')
            for k, loc in (('firstName', cp.FIRST), ('lastName', cp.LAST), ('postalCode', cp.ZIP))}
    cp.submit_continue()
    WebDriverWait(driver, 10).until(lambda d: 'checkout-step-two' in d.current_url or cp.error_count() > 0)
    err = cp.error_text(timeout=2) if cp.error_count() else ''
    print('SW-CHECKOUT-013 problem_user values=%s url=%s err=%r' % (vals, driver.current_url, err))
    expected = {'firstName': 'Zhang', 'lastName': 'San', 'postalCode': '100000'}
    assert vals == expected, (
        'DEF-S1-03（problem_user 预设注入）：结算表单写入不全，期望 %s，实际 %s；'
        '当前 URL=%s，页面报错=%r——本链路在 step-one 就断了，无法继续到概览页'
        % (expected, vals, driver.current_url, err))
    assert '/checkout-step-two.html' in driver.current_url, '填表后应进概览页，实际 %s（err=%r）' % (driver.current_url, err)
    cp.finish()
    cp.wait_step('complete')
    header = cp.complete_header()
    assert header == 'Thank you for your order!', 'problem_user 全链路完成页标题 期望 Thank you for your order!，实际 %r' % header


def test_014_performance_glitch_user_full_chain_timing(driver_factory, base_url):
    '''SW-CHECKOUT-011 附加：performance_glitch_user 全链路耗时 vs standard_user（同 D1 009 的对照组写法）'''
    # performance_glitch_user 每个跳转都带 5 秒级延迟，CI 慢轮上 20 秒默认等待不够（run 47604324417 在 wait_step('one') 超时）
    LONG = 90

    def measure(user):
        d = driver_factory()
        try:
            t0 = time.time()
            inv = login_inv(d, base_url, user)
            for name in ('Sauce Labs Backpack', 'Sauce Labs Bike Light'):
                inv.add_to_cart_by_name(name)
            CartPage(d, base_url).open().go_checkout()
            cp = CheckoutPage(d, base_url).wait_step('one', timeout=LONG)
            cp.fill_info('Zhang', 'San', '100000').submit_continue()
            cp.wait_step('two', timeout=LONG)
            cp.finish()
            cp.wait_step('complete', timeout=LONG)
            header = cp.complete_header()
            return time.time() - t0, header
        finally:
            d.quit()

    base_s, base_header = measure('standard_user')
    glitch_s, glitch_header = measure('performance_glitch_user')
    print('SW-CHECKOUT-014 standard=%.3fs glitch=%.3fs' % (base_s, glitch_s))
    assert base_header == 'Thank you for your order!', 'standard_user 全链路 期望到完成页，实际标题 %r' % base_header
    assert glitch_header == 'Thank you for your order!', 'performance_glitch_user 全链路 期望到完成页，实际标题 %r' % glitch_header
    assert glitch_s > base_s + 1.0, 'performance_glitch 应明显慢于 standard：standard=%.3fs 实际=%.3fs' % (base_s, glitch_s)