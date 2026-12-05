# -*- coding: utf-8 -*-
'''W2 的 12 条手工登录用例逐条翻译成自动化。

纪律：不写 time.sleep，只用显式等待；断言用 pytest 原生 assert，每条失败信息都带期望值与实际值；
元素定位优先 data-test（菜单按钮站内没有 data-test，退回固定 ID，见 pages/inventory_page.py）。
每个测试的 docstring 第一行就是用例编号。

断言写法：先取状态快照，再逐条断言——不允许「先等某个状态成立、再断言该状态成立」，那样断言是死代码。
'''
import time

import pytest
from selenium.webdriver.support.ui import WebDriverWait

from pages.login_page import LoginPage
from pages.inventory_page import InventoryPage

PWD = 'secret_sauce'
LOCKED = 'Epic sadface: Sorry, this user has been locked out.'
MISMATCH = 'Epic sadface: Username and password do not match any user in this service'


def open_login(driver, base_url):
    return LoginPage(driver, base_url).open()


def test_001_standard_user_can_login(driver, base_url):
    '''SW-LOGIN-001 standard_user + secret_sauce 能进入商品列表'''
    open_login(driver, base_url).login('standard_user', PWD)
    inv = InventoryPage(driver, base_url).wait_loaded()
    assert '/inventory.html' in driver.current_url, 'URL 期望 /inventory.html，实际 %s' % driver.current_url
    assert inv.item_count() == 6, '商品卡片数 期望 6，实际 %d' % inv.item_count()
    assert driver.title == 'Swag Labs', '页面标题 期望 Swag Labs，实际 %s' % driver.title
    assert inv.first_item_name() == 'Sauce Labs Backpack', '首件商品 期望 Sauce Labs Backpack，实际 %s' % inv.first_item_name()


def test_002_locked_out_user_is_rejected(driver, base_url):
    '''SW-LOGIN-002 locked_out_user 登录失败并提示账号被锁定'''
    page = open_login(driver, base_url).login('locked_out_user', PWD)
    msg = page.error_text()
    assert msg == LOCKED, '提示文案 期望 [%s]，实际 [%s]' % (LOCKED, msg)
    assert driver.current_url.rstrip('/') == base_url, 'URL 期望停留在 %s，实际 %s' % (base_url, driver.current_url)


def test_003_empty_username(driver, base_url):
    '''SW-LOGIN-003 用户名为空时提交，提示 Username is required'''
    page = open_login(driver, base_url).login('', PWD)
    msg = page.error_text()
    expect = 'Epic sadface: Username is required'
    assert msg == expect, '提示文案 期望 [%s]，实际 [%s]' % (expect, msg)
    assert driver.current_url.rstrip('/') == base_url, 'URL 期望停留在 %s，实际 %s' % (base_url, driver.current_url)


def test_004_empty_password(driver, base_url):
    '''SW-LOGIN-004 密码为空时提交，提示 Password is required'''
    page = open_login(driver, base_url).login('standard_user', '')
    msg = page.error_text()
    expect = 'Epic sadface: Password is required'
    assert msg == expect, '提示文案 期望 [%s]，实际 [%s]' % (expect, msg)


def test_005_wrong_password(driver, base_url):
    '''SW-LOGIN-005 密码错误时提示账号密码不匹配'''
    page = open_login(driver, base_url).login('standard_user', 'wrong_pass_123')
    msg = page.error_text()
    assert msg == MISMATCH, '提示文案 期望 [%s]，实际 [%s]' % (MISMATCH, msg)
    assert '/inventory.html' not in driver.current_url, 'URL 期望不在商品页，实际 %s' % driver.current_url


def test_006_username_with_spaces_not_trimmed(driver, base_url):
    '''SW-LOGIN-006 用户名带前后空格时不做 trim，登录失败'''
    page = open_login(driver, base_url).login(' standard_user ', PWD)
    msg = page.error_text()
    assert msg == MISMATCH, '未做 trim 时期望通用不匹配提示 [%s]，实际 [%s]' % (MISMATCH, msg)
    assert '/inventory.html' not in driver.current_url, 'URL 期望不在商品页，实际 %s' % driver.current_url


def test_007_password_is_case_sensitive(driver, base_url):
    '''SW-LOGIN-007 密码大小写敏感，Secret_Sauce 登录失败'''
    page = open_login(driver, base_url).login('standard_user', 'Secret_Sauce')
    msg = page.error_text()
    assert msg == MISMATCH, '提示文案 期望 [%s]，实际 [%s]' % (MISMATCH, msg)
    assert '/inventory.html' not in driver.current_url, 'URL 期望不在商品页，实际 %s' % driver.current_url


def test_008_all_demo_accounts_share_one_password(driver_factory, base_url):
    '''SW-LOGIN-008 6 个演示账号用同一密码 secret_sauce 逐一登录'''
    accounts = ['standard_user', 'locked_out_user', 'problem_user',
                'performance_glitch_user', 'error_user', 'visual_user']
    seen = []
    # 每个账号一次干净会话：CI 上「同一浏览器里删 Cookie 再登录」会让 saucedemo 的登录表单在整个
    # 页面里消失（run 47467759200 / 47468360968：htmlLen 3294→1508，DOM 里没有 form，点击自然无效），
    # 那是会话状态叠加造成的环境噪声，不是被测行为。手工执行时每换一个账号也是重新开浏览器。
    for acc in accounts:
        d = driver_factory()
        try:
            page = LoginPage(d, base_url).open().login(acc, PWD)
            if acc == 'locked_out_user':
                msg = page.error_text()
                seen.append((acc, msg, d.current_url))
                assert msg == LOCKED, 'locked_out_user 提示 期望 [%s]，实际 [%s]' % (LOCKED, msg)
            else:
                InventoryPage(d, base_url).wait_loaded()
                seen.append((acc, '/inventory.html' in d.current_url, d.current_url))
        finally:
            d.quit()
    ok = [a for a, r, u in seen if a != 'locked_out_user' and r is True]
    assert sorted(ok) == sorted(a for a in accounts if a != 'locked_out_user'), '能登录的账号 期望 5 个（除 locked_out_user），实际 %s' % ok


def test_009_performance_glitch_user_timing(driver_factory, base_url):
    '''SW-LOGIN-009 performance_glitch_user 登录耗时应显著高于 standard_user（对照组）'''
    # 对照组与实验组各用一次干净会话：不用「登录后再登出」来切换账号——登出本身依赖侧边栏动画，
    # 会把「登录耗时」的测量混进另一个高风险交互（run 47478192753 就栽在这里）。
    # 不断言绝对秒数（那要靠拍脑袋定阈值），只断言「比对照组慢」：glitch 被修好时这条会红。
    def measure(user):
        d = driver_factory()
        try:
            page = LoginPage(d, base_url).open().fill(user, PWD)
            t0 = time.time()
            page.submit()
            WebDriverWait(d, 60).until(lambda x: '/inventory.html' in x.current_url)
            elapsed = time.time() - t0
            inv = InventoryPage(d, base_url).wait_loaded()
            t1 = time.time()
            title = d.execute_script('return document.title')
            rt = time.time() - t1
            return elapsed, rt, inv.item_count(), title
        finally:
            d.quit()

    base_s, _, base_n, _ = measure('standard_user')
    path_s, rt_s, n, title = measure('performance_glitch_user')
    print('SW-LOGIN-009 base_s=%.3fs path_s=%.3fs first_roundtrip=%.3fs title=%s' % (base_s, path_s, rt_s, title))
    assert base_n == 6, '对照组商品卡片数 期望 6，实际 %d' % base_n
    assert n == 6, '商品卡片数 期望 6，实际 %d（performance_glitch_user）' % n
    assert path_s > base_s + 1.0, ('performance_glitch 应明显慢于 standard：期望 > standard(%.3fs)+1.0s，实际 %.3fs' % (base_s, path_s))


def test_010_visual_user_layout_matches_standard(driver, base_url):
    '''SW-LOGIN-010 visual_user 的登录页与商品页布局应与 standard_user 一致'''
    open_login(driver, base_url).login('standard_user', PWD)
    std = InventoryPage(driver, base_url).wait_loaded().cart_rect()
    InventoryPage(driver, base_url).logout()
    open_login(driver, base_url).login('visual_user', PWD)
    vis = InventoryPage(driver, base_url).wait_loaded().cart_rect()
    print('SW-LOGIN-010 standard=%s visual=%s' % (std, vis))
    for k in ('x', 'y', 'w', 'h'):
        assert abs(std[k] - vis[k]) <= 5, '购物车图标 %s 期望接近 standard 的 %.1f，实际 visual 的 %.1f（standard=%s visual=%s）' % (k, std[k], vis[k], std, vis)


def test_011_back_after_logout_shows_no_error(driver, base_url):
    '''SW-LOGIN-011 登出后按浏览器后退键不应回到商品页'''
    open_login(driver, base_url).login('standard_user', PWD)
    InventoryPage(driver, base_url).wait_loaded().logout()
    driver.back()
    page = LoginPage(driver, base_url)
    # 先取快照再判定：等「停在登录页」或「真的回到商品页」两种状态之一稳定下来，
    # 然后由断言给出期望/实际。不能先等 URL 变成登录页再断言 URL 不是商品页——那是死代码，
    # 真出现「后退回商品页」只会得到一条 20 秒的 TimeoutException，没有可读的失败信息。
    try:
        WebDriverWait(driver, 20).until(lambda d: d.current_url.rstrip('/') == base_url or '/inventory.html' in d.current_url)
    except Exception as e:
        print('SW-LOGIN-011 等状态稳定超时：%s，当前 URL=%s' % (e.__class__.__name__, driver.current_url))
    url = driver.current_url
    err = page.error_text(timeout=1) if page.error_displayed() else ''
    print('SW-LOGIN-011 back_url=%s error=[%s]' % (url, err))
    assert '/inventory.html' not in url, '后退后不得回到商品页：期望 %s（或同页被守卫拦下），实际 %s' % (base_url, url)
    assert not page.error_displayed(), '后退后不应出现红色报错：期望无提示，实际出现 [%s]' % err


def test_012_direct_access_when_logged_in(driver, base_url):
    '''SW-LOGIN-012 已登录会话内直接访问 /inventory.html 正常显示'''
    open_login(driver, base_url).login('standard_user', PWD)
    InventoryPage(driver, base_url).wait_loaded()
    driver.get(base_url + '/inventory.html')
    inv = InventoryPage(driver, base_url).wait_loaded()
    assert '/inventory.html' in driver.current_url, 'URL 期望 /inventory.html，实际 %s' % driver.current_url
    assert inv.item_count() == 6, '商品卡片数 期望 6，实际 %d' % inv.item_count()
