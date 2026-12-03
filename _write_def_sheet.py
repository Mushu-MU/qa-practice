# -*- coding: utf-8 -*-
import io, os
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

P = r"D:\qa-practice\测试用例-电商V1.xlsx"
wb = load_workbook(P)
name = "saucedemo-DEF"
if name in wb.sheetnames:
    del wb[name]
ws = wb.create_sheet(name)

HEAD = ["用例编号", "缺陷标题", "实验账号", "操作步骤", "预期（执行前落盘）", "实际（实验组）", "对照组结果", "归类", "截图"]
ROWS = [
["SW-DEF-001", "商品列表 6 张商品图全部指向 404 占位图（problem_user）", "problem_user（对照：standard_user）",
 "1. problem_user 登录 /inventory.html\n2. 取每张 .inventory_item_img img 的 src 与 naturalWidth\n3. 与 standard_user 同操作结果比对",
 "6 个商品各自显示对应实拍图，src 互不相同，naturalWidth>0；实验组与对照组一致",
 "6 张图全部为 sl-404-Cq1a9k9X.jpg（去重后仅 1 个 src），naturalWidth 全为 600；6 个商品名与对照组完全相同",
 "6 个不同 src（sauce-backpack / bike-light / bolt-shirt / sauce-pullover / red-onesie / red-tatt），naturalWidth 640/320/640/640/640/640",
 "预设注入缺陷（静态资源缺失）", "SW-DEF-001-a.png（对照）\nSW-DEF-001-b.png（实验）"],
["SW-DEF-002", "排序控件无效：选 Z→A 后列表不重排（problem_user）", "problem_user（对照：standard_user）",
 "1. 用原生 setter 把 .product_sort_container 设为 za 并派发 change\n2. 读 select 的 value\n3. 读 6 个商品名的顺序",
 "选 Z→A 后商品按名称降序排列，select 显示 Z to A",
 "select 的 value 仍是 az；商品顺序与 A→Z 时完全一致（Sauce Labs Backpack 起、Test.allTheThings() 收尾），未重排",
 "value=za；顺序 Test.allTheThings() T-Shirt (Red)…Sauce Labs Backpack（降序）",
 "预设注入缺陷（功能失效）", "SW-DEF-002-a.png（对照）\nSW-DEF-002-b.png（实验）"],
["SW-DEF-003", "加购行为与对照组一致——本条不成立为缺陷（problem_user）", "problem_user（对照：standard_user）",
 "1. 登录后点第 1 张卡片的 Add to cart\n2. 读 6 个按钮文案与角标数字",
 "被点商品按钮变 Remove，角标为 1，其余 5 个仍为 Add to cart",
 "按钮文案 Remove/Add to cart×5，角标 1；与对照组逐项相同",
 "Remove/Add to cart×5，角标 1（与实验组相同）",
 "观测项：无差异，不成立为缺陷", "SW-DEF-003-a.png（对照）\nSW-DEF-003-b.png（实验）"],
["SW-DEF-004", "结算必填校验被绕过：Last Name 留空仍进入概览页（error_user）", "error_user（对照：standard_user）",
 "1. 加 1 件商品，进 /cart.html 点 Checkout\n2. First Name=Zhang、Postal Code=100000、Last Name 留空\n3. 点 Continue，读 URL 与 [data-test=error]",
 "停在 /checkout-step-one.html，提示 Error: Last Name is required",
 "直接进入 /checkout-step-two.html；[data-test=error] 节点数 0，无任何提示",
 "停在 /checkout-step-one.html，提示 Error: Last Name is required（错误节点 1 个）",
 "预设注入缺陷（必填校验缺失）", "SW-DEF-004-a.png（对照）\nSW-DEF-004-b.png（实验）\nSW-DEF-004-c.png（空名进入概览页后点 Finish）"],
["SW-DEF-005", "点 Finish 静默失败：无跳转、无报错、无提示（error_user）", "error_user（对照：standard_user）",
 "1. 三项填合法值（Zhang/San/100000）→ Continue 进概览页\n2. 点 Finish，连续执行 2 次\n3. 读 URL、.complete-header 文本、[data-test=error] 数量",
 "跳到 /checkout-complete.html，页面显示 Thank you for your order!",
 "两次均停在 /checkout-step-two.html：URL 未变、h2 为空、错误节点 0、无提示弹层（点击后页面无任何可见变化）",
 "跳到 /checkout-complete.html，.complete-header = Thank you for your order!",
 "预设注入缺陷（提交动作失效）", "SW-DEF-005-a.png（对照）\nSW-DEF-005-b.png（实验）\nSW-DEF-005-c.png（第二次点 Finish 后仍停在概览页）"],
["SW-DEF-006", "购物车图标位置与尺寸走样（visual_user）", "visual_user（对照：standard_user）",
 "1. 登录 /inventory.html\n2. 取 .shopping_cart_link 的 getBoundingClientRect\n3. 记录 window.innerWidth 作为坐标参照",
 "图标在右上角固定位置、尺寸与其他账号一致（40×40，y≈10）",
 "x=1164.65, y=38.98, w=42.04, h=42.04（innerWidth 1426）",
 "x=1350.67, y=10, w=40, h=40（innerWidth 1426）",
 "预设注入缺陷（视觉布局）", "SW-DEF-006-a.png（对照）\nSW-DEF-006-b.png（实验）"],
["SW-DEF-007", "首张商品图被横向拉伸，与其余 5 张尺寸不一致（visual_user）", "visual_user（对照：standard_user）",
 "1. 登录 /inventory.html\n2. 取 6 张 .inventory_item_img img 的 getBoundingClientRect 与 src\n3. 与对照组逐张比对",
 "6 张商品图尺寸一致、比例正常，不出现拉伸",
 "第 1 张 262×239（其余 5 张 159×239）；第 1 张 src 为 sl-404 占位图，其余为正常图",
 "6 张全为 159×239，src 互不相同",
 "预设注入缺陷（视觉布局）", "SW-DEF-007-a.png（对照）\nSW-DEF-007-b.png（实验）"],
["SW-DEF-008", "登录后进入商品页耗时 5 秒（performance_glitch_user）", "performance_glitch_user（对照：standard_user）",
 "1. 打开登录页，点 Login 后按 CDP 逐次往返计时\n2. 记录路径变为 /inventory.html 的耗时\n3. 记录页面渲染后一次 JS 往返耗时与商品数",
 "实验组登录耗时与对照组同一量级（1 秒内）",
 "path_switch_s=5.004；登录后首个 JS 往返 5.0 秒；渲染完成后一次往返 0.019 秒；商品数 6",
 "path_switch_s=0.018；首个 JS 往返 0.012 秒；渲染后往返 0.0 秒；商品数 6",
 "预设注入缺陷（性能劣化）", "SW-DEF-008-a.png（对照）\nSW-DEF-008-b.png（实验）"],
["SW-DEF-009", "购物车页展示与对照组一致——本条不成立为缺陷（problem_user）", "problem_user（对照：standard_user）",
 "1. 连点前 2 张 Add to cart\n2. 进 /cart.html\n3. 读行数、每行名称与价格、角标",
 "2 行，名称为 Sauce Labs Backpack 与 Sauce Labs Bike Light，价格 $29.99 / $9.99，角标 2",
 "2 行 Backpack $29.99 / Bike Light $9.99，角标 2；与对照组逐项相同",
 "2 行 Backpack $29.99 / Bike Light $9.99，角标 2（与实验组相同）",
 "观测项：无差异，不成立为缺陷", "SW-DEF-009-a.png（对照）\nSW-DEF-009-b.png（实验）"],
]

grey = Side(style="thin", color="BFBFBF")
border = Border(left=grey, right=grey, top=grey, bottom=grey)
head_fill = PatternFill("solid", fgColor="2F5597")
for c, h in enumerate(HEAD, 1):
    cell = ws.cell(row=1, column=c, value=h)
    cell.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    cell.fill = head_fill
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = border
for r, row in enumerate(ROWS, 2):
    for c, v in enumerate(row, 1):
        cell = ws.cell(row=r, column=c, value=v)
        cell.font = Font(name="Calibri", size=11)
        cell.alignment = Alignment(vertical="top", wrap_text=True, horizontal="left")
        cell.border = border

widths = [16, 34, 26, 44, 34, 42, 34, 24, 30]
for i, w in enumerate(widths, 1):
    ws.column_dimensions[get_column_letter(i)].width = w
ws.row_dimensions[1].height = 30
for r in range(2, len(ROWS) + 2):
    ws.row_dimensions[r].height = 96
ws.freeze_panes = "A2"
wb.save(P)
print("OK sheets:", wb.sheetnames)
print("rows:", ws.max_row, "cols:", ws.max_column)
