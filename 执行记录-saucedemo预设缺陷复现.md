# saucedemo 预设缺陷复现报告（W2·D4 / 2026-12-03）

> 本清单为站点预置缺陷的复现练习，用来练缺陷报告写作，不计入个人发现，不作为对 saucedemo 的产品缺陷主张。

## 0. 范围与结论

被测对象：https://www.saucedemo.com/（Swag Labs）。本轮做 9 条（任务要求 8–10 条），编号 SW-DEF-001~009。

结论：7 条为站点预置缺陷（problem_user / error_user / visual_user / performance_glitch_user 各注入一类故障），2 条为观测项（跑了但两组无差异，不成立为缺陷）。

为什么强调「预置」：saucedemo 官方把六个账号设计成六种故障演示入口，这七条差异是站点故意做出来给人看的。说「我发现了 saucedemo 有 bug」等于没读懂测试环境；能说清「我如何用对照组把差异归因到具体账号注入」才是本轮要练的能力。

## 1. 方法：对照组

每条都在两个账号上跑同一套操作、同一套判定代码：

- 对照组：standard_user（正常账号，用来证明系统本身会做这件事）
- 实验组：problem_user / error_user / visual_user / performance_glitch_user

只有「对照组正常 + 实验组异常」同时成立，才把差异归因为账号注入的缺陷；只有实验组异常而没有对照，只能叫「看起来坏了」。

预期在执行前落盘：_d4_expectations.json 单独提交为 915cbde（SHA256 87c972533e4f2a5d43d937f6b05c53d4af1890e9724e6e12e5a2f99a1f0f85ee），结果与截图在之后的提交里，git 历史本身即是时序证据。

采集脚本：采集D4证据.py（主证据）、采集D4补充证据.py（error_user 连带事实）。主证据是脚本输出 证据/SW-DEF-evidence.json（collected_at 2026-12-03 13:21:33，Chrome 158.0.0.0）与 证据/SW-DEF-supplement.json（13:24:02）；截图只作辅助。截图共 20 个文件，按 git blob 去重后只有 11 个不同画面（口径与统计命令见 §6）——文件数不等于证据数。

## 2. 逐条记录

### SW-DEF-001 problem_user：6 个商品卡片全部显示同一张 404 占位图

- 步骤：登录 problem_user / standard_user 各一次，打开 /inventory.html，读取 6 张商品图的 src 与 naturalWidth。
- 预期：6 张图 src 各自不同、naturalWidth 大于 0。
- 实际（实验组）：6 张 src 全为 sl-404-Cq1a9k9X.jpg（去重后 1 个），naturalWidth 全 600。
- 对照组：6 个不同 src（sauce-backpack-1200x1500-CjRW-Djj.jpg、bike-light-1200x1500-DxcZRFOA.jpg、bolt-shirt-1200x1500-mR0ldpVS.jpg、sauce-pullover-1200x1500-BfbI-PSd.jpg、red-onesie-1200x1500-BrSuq0ic.jpg、red-tatt-1200x1500-E-qp6aYf.jpg），naturalWidth 640/320/640/640/640/640。
- 归类：预设注入缺陷（静态资源缺失）。商品名称两组完全一致，说明坏的是图片资源而不是数据。

### SW-DEF-002 problem_user：价格排序选 Z→A 不生效

- 步骤：打开 /inventory.html，下拉框选 za，读 select.value 与 6 个商品名的顺序。
- 预期：select.value 变为 za，列表按名称 Z→A 重排。
- 实际（实验组）：select.value 仍是 az，商品名顺序与 A→Z 时完全一致（未重排）。
- 对照组：value=za，Test.allTheThings() T-Shirt (Red) 打头、Sauce Labs Backpack 收尾。
- 归类：预设注入缺陷（功能失效）。

### SW-DEF-003 problem_user：加入购物车

- 步骤：点第 1 张卡片的 Add to cart，读按钮文案与角标。
- 预期：按钮变 Remove，角标 1。
- 实际（实验组）：第 1 张变 Remove、其余仍 Add to cart、角标 1。
- 对照组：完全相同。
- 归类：观测项——无差异，不成立为缺陷。

### SW-DEF-004 error_user：Last Name 为空时结算不被拦截

- 步骤：加 1 件商品 → /cart.html → Checkout → 填 First Name=Zhang、Last Name 留空、Postal Code=100000 → 点 Continue。
- 预期：停留在 /checkout-step-one.html，并出现 Error: Last Name is required。
- 实际（实验组）：直接进入 /checkout-step-two.html，错误节点数 0、无任何提示。
- 对照组：停在 step-one，错误节点 1 个，文案 Error: Last Name is required。
- 归类：预设注入缺陷（必填校验缺失）。

### SW-DEF-005 error_user：概览页点 Finish 无响应

- 步骤：在 /checkout-step-two.html 连续点 2 次 Finish，记录 URL、h2 文本、错误节点数。
- 预期：跳转 /checkout-complete.html，h2 为 Thank you for your order!。
- 实际（实验组）：两次点击后均停在 /checkout-step-two.html，URL 不变、h2 为空、[data-test=error] 数量 0、无提示弹层。
- 对照组：跳到 /checkout-complete.html，h2 Thank you for your order!。
- 归类：预设注入缺陷（提交动作失效，且是静默失败——用户点完不知道发生了什么）。

### SW-DEF-006 visual_user：购物车图标位置与尺寸偏移

- 步骤：读取 .shopping_cart_link 的 getBoundingClientRect 与 window.innerWidth。
- 预期：两个账号的图标位置与尺寸一致（同一页面、同一视口）。
- 实际（实验组）：x=1164.65, y=38.98, w=42.04, h=42.04。
- 对照组：x=1350.67, y=10, w=40, h=40。
- 说明：两者 window.innerWidth 均 1426，视口相同，排除「窗口大小不同」这一解释。
- 归类：预设注入缺陷（视觉布局）。

### SW-DEF-007 visual_user：首张商品图被拉伸

- 步骤：读 6 张商品图的实际渲染尺寸。
- 预期：6 张图尺寸一致。
- 实际（实验组）：第 1 张 262×239，其余 5 张 159×239；且第 1 张 src 为 sl-404 占位图。
- 对照组：6 张全为 159×239。
- 归类：预设注入缺陷（视觉布局）。262px 与 159px 的差说明是布局宽度被改写，不是图片源本身的宽高比。

### SW-DEF-008 performance_glitch_user：登录后主线程阻塞 5 秒

- 步骤：点 Login 后逐次计时每一次 CDP 往返（不用固定 sleep 等页面），记录路径切换耗时与首个 JS 往返耗时。
- 预期：两个账号登录耗时同量级。
- 实际（实验组）：path_switch_s=5.004，登录后首个 JS 往返 5.0 秒，渲染完成后 0.019 秒。
- 对照组：path_switch_s=0.018，首个往返 0.012 秒，post_load_roundtrip 0.0 秒。
- 归类：预设注入缺陷（性能劣化）。两者商品数均为 6，排除「数据量不同」。
- 截图说明：008-a 与 008-b 是同一个 blob（相同画面）。性能缺陷在画面上不可见，截图只能证明「两个账号都到达了 /inventory.html」；本条的唯一判据是 证据/SW-DEF-evidence.json 里的 path_switch_s（5.004 vs 0.018）。

### SW-DEF-009 problem_user：购物车页

- 步骤：加 2 件商品后打开 /cart.html。
- 预期：2 行商品，行内名称与价格正确。
- 实际（实验组）：2 行（Backpack $29.99 / Bike Light $9.99），角标 2。
- 对照组：完全相同。
- 归类：观测项——无差异，不成立为缺陷。

## 3. 分类统计

| 归类 | 条数 | 编号 |
| --- | --- | --- |
| 预设注入缺陷 | 7 | 001、002、004、005、006、007、008 |
| 观测项（无差异） | 2 | 003、009 |

按账号：problem_user 3 条（001 图、002 排序，003/009 为观测）、error_user 2 条（004 校验、005 Finish）、visual_user 2 条（006 图标、007 图片）、performance_glitch_user 1 条（008 计时）。

## 4. 008 的计时方法（为什么不是「感觉很卡」）

第一版 D1 曾经用「点 Login → sleep(2) → 看路径」得出 2.01 秒，那 2 秒是自己的 sleep，不是站点的耗时。这次改成：每次 CDP 往返单独计时，连续发 3 次 JS 求值，第一次返回即代表主线程可响应。

结果说明卡顿发生在导航/渲染阶段（path_switch 5.004s）而不是渲染完成后的主线程（0.019s）。这两个数字必须分开写：如果只说「登录 5 秒」，读的人会以为是接口慢；实际是渲染阶段卡住。

## 5. 局限与不确定性

- 只有 9 条，覆盖 4 个预设账号；locked_out_user 本轮未涉及（D1 已单独测过登录拦截）。
- 006/007 的坐标与尺寸基于 1426px 视口与 100% 缩放，换分辨率数值会变，结论（位置/尺寸与对照不同）不变。
- 008 的 5.004 秒是本机单次测量；换机器或换网络可能不同量级，但「与对照组相差两个数量级」这一结论稳定。
- 004 与 005 来自同一账号，error_user 是否还有其他注入点未穷举；本轮只验证了 Last Name 校验与 Finish 两个动作。
- 所有差异均按「对照组正常 + 实验组异常」归因到账号注入；这不等于证明代码层面只有这一处差异。

## 6. 截图清单（辅助证据）

文件 20 个：每条 SW-DEF-00x 的 a=对照、b=实验各一张，004/005 另有 -c。命名 SW-DEF-00x-a.png（对照）/ SW-DEF-00x-b.png（实验）。

按 git blob 哈希去重后只有 **11 个不同画面**，不是 20 份独立证据：

| 重复组（blob 前 7 位） | 文件 | 为什么相同 |
| --- | --- | --- |
| ee4a705 | 001-a、006-a、007-a、008-a、008-b | 都是 standard_user 的商品列表页（同一屏） |
| 1895879 | 001-b、002-b | 都是 problem_user 的商品列表页（6 图全为 sl-404） |
| 078fb4d | 004-b、004-c、005-b、005-c | 都是 error_user 的结算概览页 |
| b0a8cbb | 009-a、009-b | 观测项本就无差异，两组画面应当一样 |

其余 7 个为独立画面：002-a、003-a、003-b、004-a、005-a、006-b、007-b。

去重统计命令（`ls | grep -c` 只数文件个数，不能当证据数）：

    git ls-tree -r HEAD screenshots/ | grep SW-DEF | awk '{print $3}' | sort -u | wc -l    → 11

判据在 证据/SW-DEF-evidence.json，截图只证明「这一步确实发生过」。008 连这点也要打折：008-a 与 008-b 同 blob，性能差异在画面上不可见，截图只证明两账号都到达了 /inventory.html。

