# 手工用例 vs 自动化用例 一致性表（W5·D1 / 2026-12-05）

被测对象：https://www.saucedemo.com （与 W2·D1 相同的 12 条 SW-LOGIN 用例）。

- 手工结果来自 D:/qa-practice/执行记录-saucedemo登录.md（W2·D1，2026-12-03）；
- 自动化结果来自 D:/qa-practice/自动化/tests/test_login.py，证据 证据/W5D1/run-a.xml 与 证据/W5D1/run-b.xml（两遍，逐条判定完全相同）；
- 判定口径：pytest 的 passed / failed，与该用例在 xlsx 里「执行结果」列的通过 / 失败一一对应。

| 用例编号 | 手工结果 | 自动化结果 | 是否一致 |
| --- | --- | --- | --- |
| SW-LOGIN-001 | 通过 | passed | 一致 |
| SW-LOGIN-002 | 通过 | passed | 一致 |
| SW-LOGIN-003 | 通过 | passed | 一致 |
| SW-LOGIN-004 | 通过 | passed | 一致 |
| SW-LOGIN-005 | 通过 | passed | 一致 |
| SW-LOGIN-006 | 通过 | passed | 一致 |
| SW-LOGIN-007 | 通过 | passed | 一致 |
| SW-LOGIN-008 | 通过 | passed | 一致 |
| SW-LOGIN-009 | 通过 | passed | 一致（口径不同，见下） |
| SW-LOGIN-010 | 失败 | failed | 一致 |
| SW-LOGIN-011 | 失败 | failed | 一致 |
| SW-LOGIN-012 | 通过 | passed | 一致 |

## 口径不同但判定一致：SW-LOGIN-009

手工（W2·D1）用 CDP 逐次往返计时，得到两个数：点 Login 后约 1 秒路径已变为 /inventory.html，但同一页面下一次 JS 往返要 5.00 秒才返回——即「路径切换 1 秒、主线程再堵 5 秒」。

自动化（test_009）打印 SW-LOGIN-009 path_switch=5.085s first_roundtrip=0.003s：WebDriverWait 每 0.5 秒执行一次 driver.current_url，而 current_url 是一次远程调用，会被 performance_glitch_user 阻塞的主线程排队——所以轮询「看到」的路径切换时间被拉长到 5.08 秒。

结论：两个数字都真实，量的不是同一件事（一次 JS 往返 vs 一次 WebDriver 远程调用的可返回时间）。判定一致：能登录、页面 6 个商品。这也是先写预期（能登录且商品数正确）而不是先写「耗时必须 < X 秒」的原因。

## 构造方式上的差异（不影响判定）

- SW-LOGIN-006（用户名前后空格）：手工在输入框里敲「 standard_user 」，自动化用 send_keys 写入同样的字符串；saucedemo 不做 trim，两边都得到 mismatch 文案。
- SW-LOGIN-007（密码大小写）：手工输入 Secret_Sauce，自动化 send_keys('Secret_Sauce')，断言错误文案完整字符串。
- SW-LOGIN-011（登出后后退）：自动化用 driver.back() 代替手工按后退键，断言「不回到 /inventory.html」且不出现红色报错——失败原因与手工完全相同（页面出现 Epic sadface: You can only access '/inventory.html' when you are logged in.）。
- 两条失败均已登记（SW-LOGIN-010 属环境预设缺陷、SW-LOGIN-011 为路由守卫兜底体验问题），不是自动化引入的假失败：手工执行时同样是这两条失败。

## 稳定性（W5 版的「噪声底」）

连跑两遍：证据/W5D1/run-a.xml 与 证据/W5D1/run-b.xml，12 条逐条判定完全相同（10 passed / 2 failed），耗时 74.71s 与 74.22s。flaky 率 = 0/12。

## 一次真实 flake：CI 首轮 3 failed（2026.12.05）

- 现象：push 后 ui-test 首轮 run 47466517072 是红的，`tests=12 failed=3`——008 `TimeoutException`（等 20s 没等到错误提示）、010 `TimeoutException`（Logout 点完 URL 一直停在 /inventory.html）、011 `AssertionError`（后退后出现 Epic sadface 报错）。
- 判据（不靠猜，看截图与日志）：008 的失败截图是「表单已填好、无任何错误提示」——表单根本没提交；010 的失败截图是「侧边栏仍开着、页面仍是商品列表」——Logout 的点击没生效。两者都是「点下去没反应」，不是产品行为变了。
- 归因：本机同一份代码连跑 4 轮 008 都没复现；CI 是冷缓存、首屏 JS 还没水合完成时，Selenium 已经认为元素 displayed+enabled 并点了下去。点击落在水合前 → 事件处理函数还不存在 → 空操作。这类竞态在 SaaS 演示站 + 冷启动条件下才稳定复现。
- 处置：`pages/login_page.py` 的 `submit()` 与 `pages/inventory_page.py` 的 `logout()` 改成「点击 → 等副作用（出现错误节点 / 离开登录页 / 回到登录页）→ 5s 内没效果就再点一次，最多 3 次」。不引入 `time.sleep`；重试只覆盖「点击是否生效」这一层，断言本身不重试——所以 010/011 该红还是红。
- 复验：修复后连跑两遍 `证据/W5D1/run-c.xml`（73.40s）与 `run-d.xml`（70.55s），12 条逐条判定完全相同（10 passed / 2 failed），flaky 率仍是 0/12；逐例对照见 `证据/W5D1/compare-cd.json`。
- 结论边界：这次改动降低的是「点击丢失」造成的假失败，没有、也不该减少真失败的判定力——011 那一条在修复后两轮里依然稳定失败。

## 稳定性（修复前后各一对）

- 修复前（第一次交付）：`证据/W5D1/run-a.xml` / `run-b.xml`，10 passed / 2 failed，74.71s / 74.22s，逐条一致。
- 修复后：`证据/W5D1/run-c.xml` / `run-d.xml`，10 passed / 2 failed，73.40s / 70.55s，逐条一致（`compare-cd.json`）。
