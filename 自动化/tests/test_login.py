# -*- coding: utf-8 -*-
'''W2 的 12 条手工登录用例逐条翻译成自动化。

纪律：不写 time.sleep，只用显式等待；断言用 pytest 原生 assert，失败信息带实际值与期望值；
元素定位一律用 data-test，不依赖文案。每个测试的 docstring 第一行就是用例编号。
'''
import time

import pytest
from selenium.webdriver.support.ui import WebDriverWait

from pages.login_page import LoginPage
from pages.inventory_page import InventoryPage

PWD = 'secret_sauce'
LOCKED = 'Epic sadface: Sorry, this user has been locked out.'
MISMATCH = 'Epic sadface: Username and password do not match any user in this service'

def diag(driver, tag):
    '''CI 上排查「点击无效」用：打印 readyState、DOM 规模、错误节点数与浏览器控制台日志。'''
    try:
        ready = driver.execute_script('return document.readyState')
        html_len = driver.execute_script('return document.body.innerHTML.length')
        err_nodes = driver.execute_script('return document.querySelectorAll("[data-test=error]").length')
    except Exception as exc:  # noqa: BLE001
        ready, html_len, err_nodes = 'ERR:%s' % exc, -1, -1
    try:
        logs = [e['message'][:160] for e in driver.get_log('browser')][-3:]
    except Exception as exc:  # noqa: BLE001
        logs = ['no-log:%s' % exc]
    try:
        title = driver.title
        text = driver.execute_script('return (document.body && document.body.innerText || "").slice(0, 160)')
        roots = driver.execute_script('return document.querySelectorAll("#root, [data-test=login-button], [data-test=inventory-list]").length')
    except Exception as exc:  # noqa: BLE001
        title, text, roots = 'ERR:%s' % exc, '', -1
    print('DIAG[%s] url=%s ready=%s errNodes=%d htmlLen=%d title=%s roots=%d text=%s logs=%s' % (
        tag, driver.current_url, ready, err_nodes, html_len, title, roots, text.replace(chr(10), ' / '), logs))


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
    assert driver.current_url.rstrip('/') == base_url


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
    assert '/inventory.html' not in driver.current_url


def test_006_username_with_spaces_not_trimmed(driver, base_url):
    '''SW-LOGIN-006 用户名带前后空格时不做 trim，登录失败'''
    page = open_login(driver, base_url).login(' standard_user ', PWD)
    msg = page.error_text()
    assert msg == MISMATCH, '未做 trim 时期望通用不匹配提示，实际 [%s]' % msg
    assert '/inventory.html' not in driver.current_url


def test_007_password_is_case_sensitive(driver, base_url):
    '''SW-LOGIN-007 密码大小写敏感，Secret_Sauce 登录失败'''
    page = open_login(driver, base_url).login('standard_user', 'Secret_Sauce')
    msg = page.error_text()
    assert msg == MISMATCH, '提示文案 期望 [%s]，实际 [%s]' % (MISMATCH, msg)


def test_008_all_demo_accounts_share_one_password(driver, base_url):
    '''SW-LOGIN-008 6 个演示账号用同一密码 secret_sauce 逐一登录'''
    accounts = ['standard_user', 'locked_out_user', 'problem_user',
                'performance_glitch_user', 'error_user', 'visual_user']
    seen = []
    for acc in accounts:
        driver.delete_all_cookies()
        page = open_login(driver, base_url)
        page.fill(acc, PWD)
        try:
            page.submit()
            if acc == 'locked_out_user':
                diag(driver, acc)
        except AssertionError:
            diag(driver, acc + '-submit-failed')
            raise
        if acc == 'locked_out_user':
            seen.append((acc, page.error_text(), driver.current_url))
            assert page.error_text() == LOCKED, 'locked_out_user 提示 实际 [%s]' % page.error_text()
        else:
            InventoryPage(driver, base_url).wait_loaded()
            seen.append((acc, '/inventory.html' in driver.current_url, driver.current_url))
    ok = [a for a, r, u in seen if a != 'locked_out_user' and r is True]
    assert sorted(ok) == sorted(a for a in accounts if a != 'locked_out_user'), '能登录的账号 实际 %s' % ok


def test_009_performance_glitch_user_timing(driver, base_url):
    '''SW-LOGIN-009 performance_glitch_user 登录耗时可量化'''
    page = open_login(driver, base_url).fill('performance_glitch_user', PWD)
    t0 = time.time()
    page.submit()
    WebDriverWait(driver, 60).until(lambda d: '/inventory.html' in d.current_url)
    path_s = time.time() - t0
    t1 = time.time()
    driver.execute_script('return document.title')
    rt_s = time.time() - t1
    InventoryPage(driver, base_url).wait_loaded()
    print('SW-LOGIN-009 path_switch=%.3fs first_roundtrip=%.3fs' % (path_s, rt_s))
    assert '/inventory.html' in driver.current_url
    assert InventoryPage(driver, base_url).item_count() == 6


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
    WebDriverWait(driver, 20).until(lambda d: d.current_url.rstrip('/') == base_url)
    assert '/inventory.html' not in driver.current_url, '后退后不得回到商品页，实际 %s' % driver.current_url
    assert not page.error_displayed(), '后退后不应出现红色报错，实际出现 [%s]' % page.error_text()


def test_012_direct_access_when_logged_in(driver, base_url):
    '''SW-LOGIN-012 已登录会话内直接访问 /inventory.html 正常显示'''
    open_login(driver, base_url).login('standard_user', PWD)
    InventoryPage(driver, base_url).wait_loaded()
    driver.get(base_url + '/inventory.html')
    inv = InventoryPage(driver, base_url).wait_loaded()
    assert '/inventory.html' in driver.current_url
    assert inv.item_count() == 6, '商品卡片数 期望 6，实际 %d' % inv.item_count()