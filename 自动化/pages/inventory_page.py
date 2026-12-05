# -*- coding: utf-8 -*-
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

TIMEOUT = 20


class InventoryPage:
    '''商品列表页 Page Object。除 MENU 外全部用 data-test 定位。

    MENU 是整站唯一没有 data-test 的元素（React 侧边栏由 #react-burger-menu-btn 触发，站点未挂
    data-test 属性），这里退回固定 ID——这是「站点没给 data-test」的例外，不是定位纪律的破绽。
    '''

    ITEMS = (By.CSS_SELECTOR, '[data-test=inventory-item]')
    ITEM_NAME = (By.CSS_SELECTOR, '[data-test=inventory-item-name]')
    CART_LINK = (By.CSS_SELECTOR, '[data-test=shopping-cart-link]')
    BADGE = (By.CSS_SELECTOR, '[data-test=shopping-cart-badge]')
    SORT = (By.CSS_SELECTOR, '[data-test=product-sort-container]')
    MENU = (By.ID, 'react-burger-menu-btn')
    LOGOUT = (By.CSS_SELECTOR, '[data-test=logout-sidebar-link]')
    TITLE = (By.CSS_SELECTOR, '[data-test=title]')
    PRICE = (By.CSS_SELECTOR, '[data-test=inventory-item-price]')

    def __init__(self, driver, base_url):
        self.d = driver
        self.base_url = base_url

    def wait_loaded(self):
        WebDriverWait(self.d, TIMEOUT).until(lambda d: '/inventory.html' in d.current_url)
        WebDriverWait(self.d, TIMEOUT).until(EC.presence_of_element_located(self.ITEMS))
        self.wait_images_loaded()
        return self

    def wait_images_loaded(self, timeout=TIMEOUT):
        '''等 6 张商品图真的加载完（complete 且 naturalWidth>0）。

        CI 实测（run 47484639972）：图片没加载完时卡片更矮，Selenium「滚动到可见 → 取坐标 → 派发点击」
        之间页面因图片撑开而重排，点击落到空白处、静默丢失——页面看起来完全正常，按钮却一直是 Add to cart。
        本机图片快，几乎撞不上；CI 慢，一撞就是 3 次重试全空。所以点之前先等布局稳定。
        '''
        WebDriverWait(self.d, timeout).until(lambda d: all(
            d.execute_script('return arguments[0].complete && arguments[0].naturalWidth > 0', img)
            for img in d.find_elements(By.CSS_SELECTOR, '[data-test=inventory-item] img')))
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

    def logout(self, attempts=3):
        '''退出登录，并验证真的回到了登录页。

        两次事故都记在这里：
        ① run 47466517072：菜单按钮点下去、侧边栏开出来，Logout 的点击在水合前被丢弃，URL 停在 /inventory.html；
        ② run 47478192753：连续 3 次都停在 /inventory.html——侧边栏滑入动画没结束时点 Logout，点击坐标落在
           动画中间、打空了（本地快、CI 慢，所以只在 CI 复现）。
        处置：等 Logout 的 rect 连续两次采样不变（动画稳定）再点；点完验 URL，没效果就重试；
        重试前先看侧边栏是否已开，避免把已开的侧边栏又收起。
        '''
        for _ in range(attempts):
            if not self._sidebar_open():
                self.d.find_element(*self.MENU).click()
                WebDriverWait(self.d, TIMEOUT).until(EC.visibility_of_element_located(self.LOGOUT))
            self._wait_settled(self.LOGOUT)
            try:
                WebDriverWait(self.d, TIMEOUT).until(EC.element_to_be_clickable(self.LOGOUT)).click()
            except Exception:  # noqa: BLE001 - 动画期间点击丢失交给下一轮重试
                continue
            try:
                WebDriverWait(self.d, 20).until(lambda d: d.current_url.rstrip('/') == self.base_url)
                return self
            except TimeoutException:
                continue
        raise AssertionError('连续 %d 次退出登录都没回到登录页，当前 URL=%s' % (attempts, self.d.current_url))

    def _settle_rect(self, element, timeout=6):
        '''等元素 rect 连续两次采样一致（图片撑开/动画结束），避免点在移动中的元素上。'''
        state = {'last': None, 'same': 0}

        def settled(d):
            r = element.rect
            if r == state['last']:
                state['same'] += 1
            else:
                state['same'] = 0
            state['last'] = r
            return state['same'] >= 2

        try:
            WebDriverWait(self.d, timeout, poll_frequency=0.1).until(settled)
        except TimeoutException:
            pass

    def _wait_settled(self, locator, timeout=6):
        '''等元素 rect 连续两次采样一致（滑入动画结束），避免点在移动中的元素上。'''
        state = {'last': None, 'same': 0}

        def settled(d):
            r = d.find_element(*locator).rect
            if r == state['last']:
                state['same'] += 1
            else:
                state['same'] = 0
            state['last'] = r
            return state['same'] >= 2

        try:
            WebDriverWait(self.d, timeout, poll_frequency=0.1).until(settled)
        except TimeoutException:
            pass  # 动画超时也继续，交给点击结果与 URL 判定


    # ---- W5·D2 购物车用例需要的操作（一律按商品名定位，不按下标，避免「第几个」脆断言）----
    def item_prices(self):
        '''把 $29.99 这种文案换成整数分，避免浮点比较。'''
        out = []
        for e in self.d.find_elements(*self.PRICE):
            txt = e.text.strip()
            assert txt.startswith('$'), '价格文案 期望以 $ 开头，实际 [%s]' % txt
            out.append(int(round(float(txt[1:]) * 100)))
        return out

    def _item_row(self, name):
        names = self.item_names()
        for row in self.d.find_elements(*self.ITEMS):
            if row.find_element(*self.ITEM_NAME).text == name:
                return row
        raise AssertionError('商品列表里找不到 [%s]，实际 %s' % (name, names))

    def add_to_cart_by_name(self, name):
        '''加入购物车，并确认按钮真的变成了 Remove。'''
        return self._click_row_button(name, want='Remove')

    def remove_by_name(self, name):
        '''商品页移除：按键文案会从 Add to cart 变 Remove，所以按行内按钮点，不按文案找。'''
        return self._click_row_button(name, want='Add to cart')

    def _row_button_text(self, name):
        return self._item_row(name).find_element(By.CSS_SELECTOR, 'button').text.strip()

    def _click_row_button(self, name, want, attempts=3, effect_timeout=15):
        '''点行内按钮 → 等按钮文案变成 want → 没变就重试（只重试「点击是否生效」，不重试断言）。

        CI 实测（run 47481275065）：008/009/011/012 里连点 3~6 次 Add to cart，CI 上若干次点击被丢弃，
        角标一直不出现；本机 3 轮全过。和登录按钮是同一类问题——React 渲染完到事件真正挂上之间有空窗。
        所以每次点击都要验证副作用，失败信息写清点了几次、每次等了多久。
        '''
        last = None
        for i in range(attempts):
            btn = self._item_row(name).find_element(By.CSS_SELECTOR, 'button')
            self.d.execute_script("arguments[0].scrollIntoView({block: 'center'})", btn)
            self._settle_rect(btn)
            btn.click()
            try:
                WebDriverWait(self.d, effect_timeout).until(lambda d: self._row_button_text(name) == want)
                return self
            except TimeoutException:
                last = self._row_button_text(name)
                continue
        self._dump_click_debug(name, want, last)
        raise AssertionError('点 [%s] 的按钮 %d 次都没生效（每次等 %ds）：期望按钮变为 [%s]，实际 [%s]'
                             % (name, attempts, effect_timeout, want, last))

    def _dump_click_debug(self, name, want, last):
        '''点击连续失效时把现场打到 stdout（pytest 失败时会带进 Captured stdout，CI 日志里可直接读）。'''
        try:
            btn = self._item_row(name).find_element(By.CSS_SELECTOR, 'button')
            info = self.d.execute_script("""
                const e = arguments[0];
                const r = e.getBoundingClientRect();
                const x = r.left + r.width / 2, y = r.top + r.height / 2;
                const top = document.elementFromPoint(x, y);
                return {
                  rect: [r.x, r.y, r.width, r.height],
                  center: [x, y],
                  hit: top ? top.tagName + '.' + (top.className || '') : null,
                  hitText: top ? (top.innerText || '').slice(0, 30) : null,
                  scrollY: window.scrollY, innerH: window.innerHeight,
                  docH: document.documentElement.scrollHeight,
                  ready: document.readyState,
                };
            """, btn)
            import selenium
            print('CLICKDEBUG[%s] last=%r selenium=%s chrome=%s dpr=%s info=%s' % (
                name, last, selenium.__version__, self.d.capabilities.get('browserVersion'),
                self.d.execute_script('return window.devicePixelRatio'), info))
            before = self._row_button_text(name)
            try:
                ActionChains(self.d).move_to_element(btn).pause(0.3).click().perform()
                WebDriverWait(self.d, 5).until(lambda d: self._row_button_text(name) != before)
                print('CLICKDEBUG[%s] actionchains_click=works' % name)
            except TimeoutException:
                print('CLICKDEBUG[%s] actionchains_click=noeffect' % name)
            js_before = self._row_button_text(name)
            self.d.execute_script('arguments[0].click()', btn)
            try:
                WebDriverWait(self.d, 5).until(lambda d: self._row_button_text(name) != js_before)
                print('CLICKDEBUG[%s] js_click=works' % name)
            except TimeoutException:
                print('CLICKDEBUG[%s] js_click=noeffect' % name)
            try:
                for entry in (self.d.get_log('browser') or [])[-5:]:
                    print('CONSOLE %s %s' % (entry.get('level'), entry.get('message')[:200]))
            except Exception as exc:
                print('CONSOLE unavailable: %r' % (exc,))
        except Exception as exc:
            print('CLICKDEBUG failed: %r' % (exc,))

    def badge_count(self):
        '''角标数字；没有角标（0 件）时返回 0。'''
        els = self.d.find_elements(*self.BADGE)
        if not els or not els[0].is_displayed():
            return 0
        return int(els[0].text.strip())

    def badge_element_count(self):
        return len(self.d.find_elements(*self.BADGE))

    def sort_by(self, value):
        from selenium.webdriver.support.ui import Select
        Select(self.d.find_element(*self.SORT)).select_by_value(value)
        return self

    def remove_buttons_count(self):
        return len(self.d.find_elements(By.CSS_SELECTOR, '[data-test^=remove]'))

    def _sidebar_open(self):
        els = self.d.find_elements(*self.LOGOUT)
        return bool(els) and els[0].is_displayed()