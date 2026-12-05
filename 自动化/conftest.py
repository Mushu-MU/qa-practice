# -*- coding: utf-8 -*-
import os
import pathlib
import sys
import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

ROOT = HERE.parent
SHOT_DIR = ROOT / 'screenshots' / 'auto'


def pytest_addoption(parser):
    parser.addoption('--browser', default='chrome-headless', choices=['chrome', 'chrome-headless'],
                     help='chrome 有界面 / chrome-headless 无界面（默认）')
    parser.addoption('--base-url', default='https://www.saucedemo.com', help='被测站点根地址')


@pytest.fixture(scope='session')
def base_url(request):
    return request.config.getoption('--base-url').rstrip('/')


def _chromedriver():
    p = os.environ.get('CHROMEDRIVER')
    if p and pathlib.Path(p).exists():
        return p
    default = pathlib.Path('D:/tools/chromedriver/chromedriver-win64/chromedriver.exe')
    return str(default) if default.exists() else None


def _build_driver(request):
    '''按命令行参数造一个干净会话（driver fixture 与 driver_factory 共用同一套配置）。'''
    opts = Options()
    if request.config.getoption('--browser') == 'chrome-headless':
        opts.add_argument('--headless=new')
    opts.add_argument('--window-size=1426,900')
    opts.add_argument('--disable-gpu')
    opts.add_argument('--no-sandbox')
    opts.add_argument('--lang=zh-CN')
    # 浏览器控制台日志：CI 上排「点了没反应」时要能看到 JS 报错，否则只能猜
    opts.set_capability('goog:loggingPrefs', {'browser': 'ALL'})
    path = _chromedriver()
    d = webdriver.Chrome(service=Service(path), options=opts) if path else webdriver.Chrome(options=opts)
    d.set_window_size(1426, 900)
    return d


@pytest.fixture()
def driver(request):
    '''函数级 driver：每个用例一个干净会话，用例之间不共享 Cookie 与页面状态。'''
    d = _build_driver(request)
    drivers = getattr(request.node, '_drivers', None)
    if drivers is None:
        drivers = request.node._drivers = []
    drivers.append(d)
    request.node._driver = d
    yield d
    d.quit()


@pytest.fixture()
def driver_factory(request):
    '''用例内部需要「每个账号一次干净会话」时用；结束时统一 quit，不留僵尸进程。'''
    created = []

    def make():
        d = _build_driver(request)
        drivers = getattr(request.node, '_drivers', None)
        if drivers is None:
            drivers = request.node._drivers = []
        drivers.append(d)
        request.node._driver = d
        created.append(d)
        return d

    yield make
    for d in created:
        try:
            d.quit()
        except Exception:  # noqa: BLE001 - 关闭失败不应盖住用例结果
            pass


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    rep = yield
    if rep.when == 'call' and rep.failed:
        # 一个用例可能开过多个 driver（driver_factory），失败时依次尝试，直到有一张截下来：
        # 优先用主 driver，主 driver 已 quit 时再退回工厂造的那些。
        cands = list(reversed(getattr(item, '_drivers', [])))
        label = os.environ.get('AUTO_RUN', 'adhoc')
        outdir = SHOT_DIR / label
        outdir.mkdir(parents=True, exist_ok=True)
        name = item.name.replace('[', '_').replace(']', '').replace('/', '_') + '.png'
        target = outdir / name
        last_exc = None
        for d in cands:
            try:
                d.save_screenshot(str(target))
                rep.sections.append(('screenshot', str(target)))
                last_exc = None
                break
            except Exception as exc:  # noqa: BLE001 - 某个 driver 已关就换下一个
                last_exc = exc
        if last_exc is not None:
            rep.sections.append(('screenshot-error', repr(last_exc)))
    return rep