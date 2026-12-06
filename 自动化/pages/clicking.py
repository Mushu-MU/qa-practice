# -*- coding: utf-8 -*-
'''点击失效时的统一处置：真实点击优先，连续无副作用才回退 DOM click。

为什么需要这一层（证据见 缺陷报告-W5.md 第 3 节）：CI 的 headless Chrome 上，WebDriver 的
element click 有时被输入层吞掉——元素在视口内、elementFromPoint 命中的就是它、也无遮挡，
但点击没有任何副作用，而 execute_script 派发的 DOM click 正常。这不是站点缺陷，也不是用例缺陷，
是测试环境/驱动层问题，所以只在「点击是否生效」这一层重试，断言本身不重试。
'''
from selenium.common.exceptions import StaleElementReferenceException, TimeoutException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

TIMEOUT = 20


def wait_effect(driver, effect, timeout):
    '''等副作用出现；timeout=0 只判当前状态，超时不抛异常（返回值交给调用方判定）。'''
    if timeout <= 0:
        return bool(effect(driver))
    try:
        WebDriverWait(driver, timeout).until(effect)
        return True
    except TimeoutException:
        return False


def click_effective(driver, locator, effect, label, attempts=2, settle_timeout=4, effect_timeout=15):
    '''点 locator 直到 effect 成立；真实点击 attempts 次（每次等 settle_timeout 秒）无效则 DOM click。

    返回 'click'（真实点击生效）或 'js'（回退生效）；两者都不生效抛 AssertionError，
    失败信息写明点了几次、每次等多久、期望的副作用是什么——不给上层留 TimeoutException。
    '''
    for _ in range(attempts):
        try:
            el = WebDriverWait(driver, TIMEOUT).until(EC.element_to_be_clickable(locator))
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'})", el)
            el.click()
        except StaleElementReferenceException:
            continue  # 页面在找元素与点击之间重渲染了（SPA 路由切换），重找一次再点
        if wait_effect(driver, effect, settle_timeout):
            return 'click'
    try:
        el = WebDriverWait(driver, TIMEOUT).until(EC.presence_of_element_located(locator))
        driver.execute_script('arguments[0].click()', el)
    except StaleElementReferenceException:
        el = driver.find_element(*locator)
        driver.execute_script('arguments[0].click()', el)
    if wait_effect(driver, effect, effect_timeout):
        print('CLICKFALLBACK[%s] 真实点击 %d 次无副作用，改用 DOM click' % (label, attempts))
        return 'js'
    raise AssertionError('点 [%s] 真实点击 %d 次（每次等 %d 秒）+ DOM click 1 次（等 %d 秒）都没生效'
                         % (label, attempts, settle_timeout, effect_timeout))


def find_all_stable(driver, locator, timeout=10, poll_frequency=0.1):
    '''读元素列表；SPA 刚换完路由时 DOM 短暂不可读，忽略 stale 重读到可读为止。

    为什么要这一层（CI run 47613066799）：test_009 在 Cancel 已回到 /inventory.html 之后读角标，
    URL 条件已满足、但 React 还在重渲染，find_elements 抛
    `stale element reference: stale element not found in the current frame`。这是读的时机问题，
    不是断言或用例逻辑错，也不该用 sleep 绕过——用显式轮询（忽略 stale）等到 DOM 可读，再读一次。
    允许返回空列表：角标、Remove 按钮本来就可能一个都没有，这里只保证「读得动」，不保证「非空」。
    '''
    def readable(d):
        d.find_elements(*locator)  # 不抛异常即说明当前文档可读
        return True
    WebDriverWait(driver, timeout, poll_frequency=poll_frequency,
                  ignored_exceptions=(StaleElementReferenceException,)).until(readable)
    return driver.find_elements(*locator)