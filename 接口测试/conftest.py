# -*- coding: utf-8 -*-
"""pytest 自定义参数：--outdir 指定证据输出目录。

pytest 只从 conftest.py / 插件读取 addoption，写在 test 模块里不生效（会报 unrecognized arguments）。
这里解析后写入环境变量 PETSTORE_OUTDIR，test 模块导入时读取，因此 EVID 指向该目录。
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def pytest_addoption(parser):
    parser.addoption("--outdir", action="store", default=os.path.join(ROOT, "证据", "W3D2"),
                     help="证据输出目录，默认 证据/W3D2")


def pytest_configure(config):
    os.environ["PETSTORE_OUTDIR"] = config.getoption("outdir")
