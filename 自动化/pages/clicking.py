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