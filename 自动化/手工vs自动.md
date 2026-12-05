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

最终版连跑两遍：`证据/W5D1/run-g.xml`（217.40s）与 `run-h.xml`（218.02s），12 条逐条判定完全相同（10 passed / 2 failed），flaky 率 = 0/12；逐例对照见 `证据/W5D1/compare-gh.json`。首版（同一浏览器内删 Cookie 再登录）的两轮是 `run-a.xml` / `run-b.xml`（74.71s / 74.22s），也一致——但它们只在本机成立，见下一节。

## 一次真实 flake：CI 五连红，根因在用例写法（2026.12.05）

首版 push 后 ui-test 连续 5 次红（47466517072 → 47467480187 → 47467759200 → 47468360968 → 47468628767），每次都是 `tests=12 failed=3`，且多出来的那条固定是 008。010（visual 布局）与 011（后退报错）本来就该红，是已登记缺陷；008 是本机从没复现过的假失败。

排查过程（每一步都留了证据，不靠猜）：

1. 首轮 008 报 `TimeoutException`（等 20s 没等到错误提示）。失败截图是「表单已填好、无任何错误提示」——表单根本没提交。于是先假设「Selenium 认为元素可点、React 还没水合，点击落了空」，给 `submit()` / `logout()` 加了「点击→验副作用→没效果重试」。结果第二轮依旧红，只是报错变成了「点了 3 次都没生效」。
2. 加一次性诊断（浏览器控制台日志 + readyState + DOM 规模 + 根节点数），跑第三轮：失败时 `url=/`、`title=Swag Labs`、`htmlLen=3294→1508`，页面里只剩页脚「Accepted usernames are…」，登录表单整个消失。这不是「慢」，是 saucedemo 的登录视图被卸载且没有重新挂载。
3. 定位：这条用例在同一个浏览器里先登录 standard_user、`delete_all_cookies()`、再登录下一个账号。**登录视图卸载 + 删除 Cookie 的组合**让 SPA 停在一个半渲染状态；本机能过是因为时序恰好不同。

处置：`test_008` 改成「每个账号一次干净会话」（`conftest.py` 新增 `driver_factory`，用例内 new driver、用完 quit）。手工执行这条用例时，换账号本来也是重新开浏览器——自动化就该按手工的真实步骤来，而不是为了省时间复用会话。

复验：`run-g.xml` / `run-h.xml` 两遍 10 passed / 2 failed 且逐条一致（`compare-gh.json`）；CI run 47470316587 由 `gate.py` 判绿，日志 `tests=12 failed=2`、`仅剩已登记缺陷 SW-LOGIN-010 / SW-LOGIN-011 失败，门禁通过`。

两条边界：①重试只覆盖「点击是否生效」这一层，断言本身不重试，所以 010/011 该红还是红；②本轮改的是环境噪声，不是放宽判据——CI 里 008 通过、010/011 稳定失败，说明 12 条用例的判定力没有被削弱。

## 稳定性（修复前后各一对）

- 首版（同一浏览器内删 Cookie 再登录，只在本机成立）：`证据/W5D1/run-a.xml` / `run-b.xml`，10 passed / 2 failed，74.71s / 74.22s，逐条一致（`compare.json`）。
- 最终版（每账号一次干净会话）：`证据/W5D1/run-g.xml` / `run-h.xml`，10 passed / 2 failed，217.40s / 218.02s，逐条一致（`compare-gh.json`）。两版都跑得久是因为 008 要开 6 个浏览器会话——用真实步骤换稳定性，这个代价是值的。
