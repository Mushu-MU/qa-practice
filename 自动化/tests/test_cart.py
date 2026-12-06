# -*- coding: utf-8 -*-
'''W2 的 12 条手工购物车用例（SW-CART-001~012）逐条翻译成自动化。

纪律（同 W5·D1，并复用 D1 修正后的写法）：
  1. 不写 time.sleep；等待只用于「等元素出现 / 等状态稳定」，绝不「先等某状态成立、再断言该状态成立」；
  2. 每例先取快照（名称列表、价格、角标、行数），再逐条断言，每条失败信息带期望值与实际值；
  3. 排序一律用代码比较（sorted / 逐位比对），金额一律换算成整数分；不靠眼睛看图；
  4. 需要「换一个干净会话」时用 driver_factory 新开 driver，不用删 Cookie 假装新会话。
'''
import pytest
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from pages.login_page import LoginPage
from pages.inventory_page import InventoryPage
from pages.cart_page import CartPage

PWD = 'secret_sauce'
ALL_NAMES = [
    'Sauce Labs Backpack',
    'Sauce Labs Bike Light',
    'Sauce Labs Bolt T-Shirt',
    'Sauce Labs Fleece Jacket',
    'Sauce Labs Onesie',
    'Test.allTheThings() T-Shirt (Red)',
]
# locked_out_user 登不进商品页（SW-LOGIN-002），无法加购，所以参数里只有 5 个可登录账号
LOGIN_ACCOUNTS = ['standard_user', 'problem_user', 'performance_glitch_user', 'error_user', 'visual_user']
BADGE = InventoryPage.BADGE


def open_inv(driver, base_url, user='standard_user'):
    LoginPage(driver, base_url).open().login(user, PWD)
    return InventoryPage(driver, base_url).wait_loaded()


def wait_badge(driver):
    '''等角标元素出现（结构层等待，不在等待里判数值）。'''
    return WebDriverWait(driver, 20).until(EC.visibility_of_element_located(BADGE))


def test_001_inventory_structure(driver, base_url):
    '''SW-CART-001 商品列表 6 张卡片，名称/价格/加购按钮齐全且不重复'''
    inv = open_inv(driver, base_url)
    names = inv.item_names()
    prices = inv.item_prices()
    badge = inv.badge_count()
    assert len(names) == 6, '商品卡片数 期望 6，实际 %d：%s' % (len(names), names)
    assert sorted(names) == sorted(ALL_NAMES), '商品名称集合 期望 %s，实际 %s' % (sorted(ALL_NAMES), sorted(names))
    assert len(set(names)) == len(names), '商品名称不应重复，实际 %s' % names
    assert len(prices) == 6 and all(p > 0 for p in prices), '6 个价格都应为正数（单位：分），实际 %s' % prices
    assert inv.remove_buttons_count() == 0, '初始购物车为空时不应有 Remove 按钮，实际 %d 个' % inv.remove_buttons_count()
    assert badge == 0, '初始角标 期望 0，实际 %d' % badge


def test_002_sort_name_a_to_z(driver, base_url):
    '''SW-CART-002 Name (A to Z) 排序结果按代码比较为升序'''
    inv = open_inv(driver, base_url)
    before = inv.item_names()
    inv.sort_by('az')
    after = inv.item_names()
    assert sorted(after) == sorted(before), '排序不应改变商品集合 期望 %s，实际 %s' % (sorted(before), sorted(after))
    assert after == sorted(after), 'A→Z 期望升序 %s，实际 %s' % (sorted(after), after)


def test_003_sort_name_z_to_a(driver, base_url):
    '''SW-CART-003 Name (Z to A) 排序结果按代码比较为降序'''
    inv = open_inv(driver, base_url)
    inv.sort_by('za')
    after = inv.item_names()
    assert after == sorted(after, reverse=True), 'Z→A 期望降序 %s，实际 %s' % (sorted(after, reverse=True), after)


def test_004_sort_price_low_to_high(driver, base_url):
    '''SW-CART-004 Price (low to high) 价格序列非递减（整数分比较）'''
    inv = open_inv(driver, base_url)
    inv.sort_by('lohi')
    prices = inv.item_prices()
    assert prices == sorted(prices), '价格低到高 期望非递减（单位分）%s，实际 %s' % (sorted(prices), prices)


def test_005_sort_price_high_to_low(driver, base_url):
    '''SW-CART-005 Price (high to low) 价格序列非递增（整数分比较）'''
    inv = open_inv(driver, base_url)
    inv.sort_by('hilo')
    prices = inv.item_prices()
    assert prices == sorted(prices, reverse=True), '价格高到低 期望非递增（单位分）%s，实际 %s' % (sorted(prices, reverse=True), prices)


def test_006_sort_toggle_is_stable(driver, base_url):
    '''SW-CART-006 排序来回切换后，同价的两件商品保持原有相对顺序'''
    inv = open_inv(driver, base_url)
    inv.sort_by('lohi')
    first = inv.item_names()
    first_prices = inv.item_prices()
    inv.sort_by('hilo')
    mid_prices = inv.item_prices()
    inv.sort_by('lohi')
    last = inv.item_names()
    last_prices = inv.item_prices()
    assert mid_prices == sorted(mid_prices, reverse=True), '切换后高到低 期望非递增 %s，实际 %s' % (sorted(mid_prices, reverse=True), mid_prices)
    assert first_prices == last_prices, '两轮 low→high 的价格序列 期望相同，实际 %s vs %s' % (first_prices, last_prices)
    assert first == last, '两轮 low→high 的商品顺序 期望相同，实际 %s vs %s' % (first, last)
    # $15.99 两件：稳定排序下应保持它们在原始（A→Z）里的相对顺序
    pair = ['Sauce Labs Bolt T-Shirt', 'Test.allTheThings() T-Shirt (Red)']
    assert pair[0] in first and pair[1] in first, '同价对 期望都在列表里，实际 %s' % first
    assert first.index(pair[0]) < first.index(pair[1]), '同价商品相对顺序 期望 %s 在 %s 前，实际 %s' % (pair[0], pair[1], first)


@pytest.mark.parametrize('user', LOGIN_ACCOUNTS, ids=LOGIN_ACCOUNTS)
def test_007_badge_is_one_after_one_add(driver, base_url, user):
    '''SW-CART-007 各账号加入 1 件商品后角标都是 1'''
    inv = open_inv(driver, base_url, user)
    inv.add_to_cart_by_name('Sauce Labs Backpack')
    el = wait_badge(driver)
    assert el.text.strip() == '1', '[%s] 角标 期望 1，实际 [%s]' % (user, el.text.strip())
    assert inv.remove_buttons_count() == 1, '[%s] Remove 按钮 期望 1 个，实际 %d 个' % (user, inv.remove_buttons_count())


def test_008_badge_counts_three(driver, base_url):
    '''SW-CART-008 加入 3 件商品后角标为 3'''
    inv = open_inv(driver, base_url)
    for name in ('Sauce Labs Backpack', 'Sauce Labs Bike Light', 'Sauce Labs Bolt T-Shirt'):
        inv.add_to_cart_by_name(name)
    el = wait_badge(driver)
    assert el.text.strip() == '3', '角标 期望 3，实际 [%s]' % el.text.strip()
    assert inv.remove_buttons_count() == 3, 'Remove 按钮 期望 3 个，实际 %d 个' % inv.remove_buttons_count()


def test_009_badge_survives_refresh(driver, base_url):
    '''SW-CART-009 刷新商品页后角标仍为 3'''
    inv = open_inv(driver, base_url)
    for name in ('Sauce Labs Backpack', 'Sauce Labs Bike Light', 'Sauce Labs Bolt T-Shirt'):
        inv.add_to_cart_by_name(name)
    wait_badge(driver)
    driver.refresh()
    inv = InventoryPage(driver, base_url).wait_loaded()
    el = wait_badge(driver)
    assert el.text.strip() == '3', '刷新后角标 期望 3，实际 [%s]' % el.text.strip()


def test_010_cart_not_shared_across_sessions(driver, driver_factory, base_url):
    '''SW-CART-010 换会话登录后购物车应为空（同一浏览器 vs 全新会话分别观测）'''
    # 手工那条（W2·D2）判失败：登出/重登后角标仍为 3，因为购物车存在 localStorage 的 cart-contents 里。
    # 自动化照抄同一个断言（期望 0），不许为了变绿改成「期望 3」。两种「换会话」分别观测：
    #   ①同一 profile：删 Cookie 后重新登录 —— 等价手工那条的做法，localStorage 仍在；
    #   ②全新 profile：新开 driver —— 干净的浏览器配置，localStorage 为空。
    inv = open_inv(driver, base_url)
    for name in ('Sauce Labs Backpack', 'Sauce Labs Bike Light', 'Sauce Labs Bolt T-Shirt'):
        inv.add_to_cart_by_name(name)
    wait_badge(driver)

    driver.delete_all_cookies()
    driver.get(base_url + '/')
    LoginPage(driver, base_url).open().login('standard_user', PWD)
    inv2 = InventoryPage(driver, base_url).wait_loaded()
    same_profile = inv2.badge_count()

    d2 = driver_factory()
    try:
        LoginPage(d2, base_url).open().login('standard_user', PWD)
        fresh = InventoryPage(d2, base_url).wait_loaded().badge_count()
    finally:
        d2.quit()
    print('SW-CART-010 same_profile=%d fresh_profile=%d' % (same_profile, fresh))
    # 先断不会失败的那半（全新 profile 应为 0），再断本来就要失败的 half——
    # 否则 same_profile 先挂，fresh 那条永远不执行，而它恰恰是这条用例要证明的另一半。
    assert fresh == 0, '全新 profile 登录：期望角标 0，实际 %d' % fresh
    assert same_profile == 0, ('同一 profile 删 Cookie 后重新登录：期望角标 0，实际 %d（与手工一致：cart-contents 仍在 localStorage）' % same_profile)


def test_011_badge_decrements_then_disappears(driver, base_url):
    '''SW-CART-011 购物车 2→1 时角标递减，减到 0 时角标消失'''
    inv = open_inv(driver, base_url)
    inv.add_to_cart_by_name('Sauce Labs Backpack')
    inv.add_to_cart_by_name('Sauce Labs Bike Light')
    el = wait_badge(driver)
    assert el.text.strip() == '2', '加 2 件后角标 期望 2，实际 [%s]' % el.text.strip()
    inv.remove_by_name('Sauce Labs Backpack')
    el = wait_badge(driver)
    assert el.text.strip() == '1', '移除 1 件后角标 期望 1，实际 [%s]' % el.text.strip()
    inv.remove_by_name('Sauce Labs Bike Light')
    # 只等「状态稳定」（0 或 1 个节点），判定交给下面带期望/实际的断言——否则角标真不消失时
    # 只会得到 20 秒后的 TimeoutException，没有实际值也没有期望值（与 SW-LOGIN-011 同一个病）。
    WebDriverWait(driver, 20).until(lambda d: InventoryPage(d, base_url).badge_element_count() in (0, 1))
    elems = inv.badge_element_count()
    count = inv.badge_count()
    assert elems == 0 and count == 0, '清空后角标 期望节点数 0、读数 0，实际节点数 %d、读数 %d' % (elems, count)


def test_012_remove_all_from_cart_page(driver, base_url):
    '''SW-CART-012 加满 6 件→购物车页 6 行；全部移除后为空态'''
    inv = open_inv(driver, base_url)
    for name in ALL_NAMES:
        inv.add_to_cart_by_name(name)
    el = wait_badge(driver)
    assert el.text.strip() == '6', '加满后角标 期望 6，实际 [%s]' % el.text.strip()
    assert inv.remove_buttons_count() == 6, '加满后 Remove 按钮 期望 6 个，实际 %d 个' % inv.remove_buttons_count()
    cart = CartPage(driver, base_url).open()
    rows = cart.item_count()
    names = cart.cart_item_names()
    assert rows == 6, '购物车行数 期望 6，实际 %d：%s' % (rows, names)
    assert sorted(names) == sorted(ALL_NAMES), '购物车商品集合 期望 %s，实际 %s' % (sorted(ALL_NAMES), sorted(names))
    removed = cart.remove_all()
    rows_after = cart.item_count()
    assert rows_after == 0, '全部移除后行数 期望 0，实际 %d（已移除 %s）' % (rows_after, removed)
    assert len(removed) == 6, '被移除商品数 期望 6，实际 %d：%s' % (len(removed), removed)
    assert cart.has_continue_shopping(), '空购物车应保留 Continue Shopping，实际页面找不到该按钮'
