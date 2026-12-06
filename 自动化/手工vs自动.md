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

最终版（W5·D1 修正断言后重跑）连跑两遍：`证据/W5D1/run-i.xml` 与 `run-j.xml`，12 条逐条判定完全相同（10 passed / 2 failed），逐例对照见 `证据/W5D1/compare-ij.json`。

但「flaky 0/12」这个说法只对「本机两轮」成立，不能当成全程结论。同一套用例在 CI 上曾经**连续 5 红**，每次多一条 008；根因是用例写法（同一浏览器里删 Cookie 再登录 → 登录视图被卸载），修复后 2 红 10 绿并连续 3 次绿。真实的稳定性记录是「5 红 → 定位 → 修复 → 稳定绿」，写成 0/12 会把这个过程抹掉。

更早的两对留档：`run-a.xml` / `run-b.xml`（74.71s / 74.22s，首版同浏览器删 Cookie 的写法）与 `run-g.xml` / `run-h.xml`（217.40s / 218.02s，改成每账号干净会话后），两对内部都逐条一致；前一对只在本机成立，见下一节。

两轮的墙钟时间分别是 374.6s 与 452.2s，单个用例最大差到 40 倍（004 在 i 是 4.5s、在 j 是 191s）——那是本机负载波动，不是用例行为变化，所以**判定只看 verdict，不看耗时**；耗时只有 009 那条按「比对照组慢」参与判定。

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

## W5·D2：SW-CART 12 条（2026.12.05）

被测：https://www.saucedemo.com/inventory.html 与 /cart.html；手工结果来自 D:/qa-practice/执行记录-saucedemo商品与购物车.md（W2·D2，2026.12.03）；自动化在 自动化/tests/test_cart.py，稳定性证据见本文件最后一节（最终版 `run-o` 两轮 + CI 两次，`compare-o.json`）。

| 用例编号 | 手工结果 | 自动化结果 | 是否一致 | 自动化的判据（与手工的对应关系） |
| --- | --- | --- | --- | --- |
| SW-CART-001 | 通过 | passed | 一致 | 6 张卡片、名称集合等于 6 个已知商品、无重复、价格全为正整数分、初始无 Remove、角标为 0——手工的「结构完整」拆成可判定断言 |
| SW-CART-002 | 通过 | passed | 一致 | 取 DOM 顺序的名称数组，与 sorted() 逐位比对 |
| SW-CART-003 | 通过 | passed | 一致 | 与 sorted(reverse=True) 逐位比对 |
| SW-CART-004 | 通过 | passed | 一致 | 价格转整数分后非递减（不看文案字符串） |
| SW-CART-005 | 通过 | passed | 一致 | 价格整数分非递增 |
| SW-CART-006 | 通过 | passed | 一致 | lohi→hilo→lohi 三轮取顺序，两次 lohi 完全相同，且两个 $15.99 商品的相对顺序不变（Bolt T-Shirt 在 Test.allTheThings() 之前） |
| SW-CART-007 | 通过 | passed | 一致（覆盖更宽） | 手工只跑了 standard_user 一条；自动化用 @pytest.mark.parametrize 覆盖 5 个可登录账号（locked_out_user 登不进商品页，见 SW-LOGIN-002），每条 ids 带账号名，junit 里能直接看出是哪个账号挂的 |
| SW-CART-008 | 通过 | passed | 一致 | 连加 3 件后角标 == 3 |
| SW-CART-009 | 通过 | passed | 一致 | driver.refresh() 后角标仍 == 3 |
| SW-CART-010 | 失败 | failed | 一致 | 见下一节：手工与自动化都是「期望 0、实际 3」，断言没有改 |
| SW-CART-011 | 通过 | passed | 一致 | 2→1 角标递减；减到 0 时 `[data-test=shopping-cart-badge]` 节点数为 0（不是显示 0） |
| SW-CART-012 | 通过 | passed | 一致 | 加满 6 件 → /cart.html 6 行 → remove_all() 后 0 行且 Continue Shopping 仍在 |

## 唯一失败的 SW-CART-010：手工与自动化的「换会话」不是同一件事

手工（W2·D2）：加 3 件 → 登出 → 重新登录 → 角标仍为 3，`localStorage` 的 `cart-contents` 未清 → 与「换会话应为 0」的预期不符，判失败。

自动化（test_010_cart_not_shared_across_sessions）把「换会话」拆成两种，分别观测并分别断言：

- 同一 profile：加 3 件 → `driver.delete_all_cookies()` → 重新登录 → 角标 3（localStorage 还在）；
- 全新 profile：`driver_factory()` 新开 driver → 登录 → 角标 0。

运行输出 `SW-CART-010 same_profile=3 fresh_profile=0`，三轮完全相同。**自动化结果与手工结论一致（都是失败），但两者证的命题不完全相同**：手工证的是「登出+重登不清购物车」，自动化证的是「删 Cookie 不清购物车，只有换浏览器配置才清」。差别在于手工走了登出（会触发前端登出流程），自动化没有走登出、直接删 Cookie——所以严格说，自动化只对「删 Cookie」成立，对「正常登出」这条路径没有覆盖。这一点写在这里，不靠一句「一致」盖过去。

断言没有为变绿而改：`assert same_profile == 0` 保留原预期（0），失败信息写明「与手工一致：cart-contents 仍在 localStorage」。该条已登记进 自动化/gate.py 的 KNOWN 并附用例编号与理由。

## 稳定性：本机两轮 + CI 两次，逐条一致（W5·D2）

| 轮次 | junit | tests | failed | 墙钟 |
| --- | --- | --- | --- | --- |
| 1 | 证据/W5D2/run-o/1.xml | 28 | 3 | 435.90s |
| 2 | 证据/W5D2/run-o/2.xml | 28 | 3 | 434.39s |

28 个 test = 登录 12 + 购物车 16（007 参数化 5 个账号）。两轮 failed 集合完全相同，`verdicts_identical=true`（证据/W5D2/compare-o.json）：SW-LOGIN-010、SW-LOGIN-011、SW-CART-010。判定只看 verdict，不看墙钟——两轮差 1.5s 属机器负载（比 run-m 慢约 30s，是新增的「等图片加载完」成本）。第三轮稳定性证据不在本机，在 CI：两次独立运行 47490052867（1:56）、47490893863（1:49）都是 3 failed / 25 passed，门禁通过。

墙钟差异要写清，否则读者会怀疑「跑的不是同一套」：本机 435.90s / 434.39s，CI 快轮 68.40s（47484458199）、慢轮 518.91s（47492499438），同一套 28 条差了 6 倍。原因有二：①本机 Windows 每条用例都新起一个 Chrome（3~8 秒/次），CI headless 启动快；②CI 慢轮会触发 `CLICKFALLBACK` 兜底（真实点击 2 次各等 4 秒）并把失败重试的 15~40 秒等待吃满（399 秒那次就是失败重试）。所以墙钟只作参考，判定只看 verdict。

W5·D3 第一段改完断言（011 先快照后判定、010 断言换序、012 走 `has_continue_shopping()`）后重跑两轮：`证据/W5D3/run-p.xml` 420.39s、`run-q.xml` 416.71s，两轮 28 条逐条一致（`compare-p-q.json`，`verdicts_identical=true`），失败仍只有 SW-LOGIN-010 / SW-LOGIN-011 / SW-CART-010。这就是「改了断言的写法，判定没变」的证据。

### 一次 CI 假失败：点击被丢弃（run 47481275065）

`run-k` 那版代码（提交 c6cf155）本机三轮全过，推到 CI 却红了：`tests=28 failed=8`，除三条已登记失败外多出 007[error_user]、008、009、011、012——全部是加购/移除后「等角标出现」超时。

看失败截图才判得清：008 加了 3 件后页面上一个 Remove 都没有、角标是空的；012 只加进了 1 件（6 次点击只生效 1 次）。也就是说点击丢了，不是断言错，也不是站点坏了。

定位：与登录按钮同一类问题——React 渲染完到事件监听真正挂上之间有窗口，CI 机器慢，这段窗口里点下去的 click 会被丢弃；本机快，所以三轮都没复现。

处置：只给「点击是否生效」这一层加有边界重试，断言与预期都不动——

- `InventoryPage._click_row_button(name, want, attempts=3, effect_timeout=15)`：点完等该行按钮文案真的变成 Remove（加购）或 Add to cart（移除），没变再点；失败信息写清点了几次、每次等多久、最后文案是什么。
- `CartPage.remove_all()`：每次点完等购物车行数真的减少，没减少再点，仍不减少才报错并给出期望/实际行数。

但这一版（commit 9496325）在 CI 上只绿了一次（run 47484458199，68.40s），下一次同代码的运行又红了（run 47484639972，206.02s）：007 的 error_user / performance_glitch_user / visual_user 三条全部「点 3 次都没生效」，而 standard_user / problem_user 通过——说明不是账号问题，是这台 runner 那一轮特别慢。

第二轮定位：失败截图里图片都已加载、页面完全正常，按钮还是 Add to cart。区别在时间——Selenium 的点击是「滚动到可见 → 取坐标 → 派发点击」三步，卡片里的商品图还在下载时卡片更矮，图片撑开会让布局重排，坐标就落空了；点击打空不会抛异常，只会静默无效。本机图片快，撞不上。

第二轮处置（只影响「怎么点」，不改判据）：`InventoryPage.wait_images_loaded()` 在 `wait_loaded()` 里等 6 张图 `complete && naturalWidth>0`；`_click_row_button()` 每次点击前 `scrollIntoView({block:'center'})` 并等该按钮 rect 连续两次采样不变（`_settle_rect`）。

复验：`run-n` 三轮 3 failed / 25 passed，逐条一致（`compare-n.json`，435.80 / 432.39 / 434.47s）。

### 第三次「假失败」：CI 上真实鼠标/键盘输入被吞（run 47488526576 / 47488984545 / 47489507300）

`run-n` 的代码推到 CI 后仍红了：`10 failed, 18 passed in 399.17s`，其中 007 的五个账号全挂、008/009/012 也挂，报错都是「点 Add to cart 3 次都没生效」。本机同一份代码两轮全过，说明不是断言问题，是「点不动」。

为了不再靠猜，我在失败路径里打现场（诊断提交 154f11c / 11f1e9a / 1bb1cb8，事后已删）：

```
CLICKDEBUG[Sauce Labs Backpack] last='Add to cart' selenium=4.9.0 chrome=158.0.8127.88 dpr=1
  info={'rect': [485.5, 339, 160, 34], 'center': [565.5, 356], 'innerH': 757, 'scrollY': 0,
        'hit': 'BUTTON.btn btn_primary btn_small btn_inventory ', 'ready': 'complete'}
CLICKDEBUG[...] enter_key=noeffect
CLICKDEBUG[...] js_click=works
```

读法：按钮完整在视口里（innerH=757，按钮 y 339~373），`elementFromPoint` 在按钮中心命中的就是这颗 BUTTON（没有遮挡），DPR=1；但 WebDriver 的 element click 无效、ActionChains 的 move+click 无效、聚焦后按 ENTER 也无效，只有 `execute_script('arguments[0].click()')` 一次就生效。结论：那一轮 CI 上真实输入事件（鼠标与键盘）被吞掉了，DOM 派发的 click 正常——不是我们的定位或断言的问题，也不是 React 水合问题（水合没完成时 JS click 也不会生效）。

处置（不碰判据，只碰「怎么点」）：`_click_row_button()` 与 `CartPage.remove_all()` 改成「真实点击优先（2 次，每次等 4s 副作用）→ 仍无副作用则 DOM click」，回退时打印 `CLICKFALLBACK[...]`，CI 日志里可以直接数有几处回退；断言、期望、门禁一条没改。

复验：`run-o` 本机两轮 3 failed / 25 passed，逐条一致（`compare-o.json`，435.90 / 434.39s）；CI 三次绿：47490052867（1:56）与 47490893863（1:49）没有出现 `CLICKFALLBACK`；47491715231（7:51）是慢轮，日志里出现 3 条 `CLICKFALLBACK`（Backpack / Bike Light / Bolt T-Shirt）而判定仍是 3 failed / 25 passed——回退触发时日志可见、断言不变，这才算证明兜底层真的能用。

### 另一次 CI 假失败：logout 点在动画中间（run 47478192753）

009 当时挂在 `logout()`（「连续 3 次退出登录都没回到登录页」），根因是侧边栏滑入动画没结束就点 Logout，坐标打空。处置是 `InventoryPage._wait_settled()` 等 rect 连续两次采样不变再点，并把 009 改成两组各一次干净会话（不再用登出切换账号）。这不是放宽判据——009 的计时断言（比对照组慢 1 秒以上）仍然在。
## W5·D3：SW-CHECKOUT 12 条

- 手工结果来自 `D:/qa-practice/执行记录-saucedemo结算流程.md`（W2·D3，12 条全部真跑，通过 11 / 失败 1）；
- 自动化结果来自 `自动化/tests/test_checkout.py`，证据 `证据/W5D3/run-r.xml` 与 `证据/W5D3/run-s.xml`（全量两轮，逐条判定一致）；
- 判定口径同前：pytest 的 passed / failed 对应 xlsx「执行结果」列的通过 / 失败。

| 用例编号 | 手工结果 | 自动化结果 | 是否一致 |
| --- | --- | --- | --- |
| SW-CHECKOUT-001 | 通过 | passed | 一致（标题 `Checkout: Your Information`、三个输入框 data-test 齐全） |
| SW-CHECKOUT-002 | 通过 | passed | 一致（`Error: First Name is required`） |
| SW-CHECKOUT-003 | 通过 | passed | 一致（`Error: Last Name is required`） |
| SW-CHECKOUT-004 | 通过 | passed | 一致（`Error: Postal Code is required`） |
| SW-CHECKOUT-005 | 通过 | passed | 一致（三项全空只报 First Name，错误节点数 = 1） |
| SW-CHECKOUT-006 | 通过 | passed | 一致（合法输入 → /checkout-step-two.html） |
| SW-CHECKOUT-007 | 通过 | passed | 一致（2999 + 240 = 3239 分） |
| SW-CHECKOUT-008 | 通过 | passed | 一致（6 件 12994 + 1040 = 14034 分，反推税率 8%） |
| SW-CHECKOUT-009 | 通过 | passed | 一致（Cancel 回 /inventory.html，角标仍 6、Remove 仍 6） |
| SW-CHECKOUT-010 | 失败（未被拦，可完成下单） | failed（未被拦，可完成下单） | 一致（缺陷 DEF-S1-02 被自动化复现） |
| SW-CHECKOUT-011 | 通过 | passed | 一致（完成页 → Back Home → 角标 0、cart-contents 为 null） |
| SW-CHECKOUT-012 | 通过 | passed | 一致（刷新前后三项金额文本完全相同） |

**12 条全部一致，其中 010 是「双方都失败」的一致。** 这条用例是 W5 最值钱的一条：W2 手工发现 DEF-S1-02 时只能留下三张截图与脚本判据，现在它变成一个可以反复执行的回归——不加商品直接访问 `/checkout-step-one.html`，表单照常渲染，还能一路走到 `Thank you for your order!`。自动化实测原文（junit failure message）：

```
cart_items=0 redirected=False url_one=https://www.saucedemo.com/checkout-step-one.html
form=True two=https://www.saucedemo.com/checkout-step-two.html
money={'subtotal': 'Item total: $0', 'tax': 'Tax: $0.00', 'total': 'Total: $0.00'}
done=https://www.saucedemo.com/checkout-complete.html done_text='Thank you for your order!'
```

### 与「一致性」无关的两条新增覆盖

- `test_013_problem_user_full_chain`：problem_user 跑一遍全链路。W2 手工没跑过 problem_user 的结算，所以这不是一致性条目，是新增覆盖——它当场发现了新问题：结算表单写入不全，`values={'firstName': 'n', 'lastName': '', 'postalCode': '100000'}`，First Name 只剩最后一个字符，链路在 step-one 就按 `Error: Last Name is required` 断掉。已登记 DEF-S1-03（站点预设注入缺陷，与登录 010 的 visual_user 同类）。
- `test_014_performance_glitch_user_full_chain_timing`：performance_glitch_user 跑一遍全链路并记秒数，写法与登录 009 相同——先跑 standard_user 记基准，再跑 glitch 账号，断言「比基准慢 1 秒以上」，不做绝对阈值判定。实测（`证据/W5D3/timing.log`，单独 `-s` 跑两条）：`standard=4.058s glitch=9.384s`；同一份日志里登录 009 是 `base_s=0.104s path_s=5.106s`。之所以要单独跑：pytest 默认捕获 stdout，**通过的用例的 print 不进 junit**，全量 junit 里查不到秒数。

### 金额与校验的口径（为什么这么写）

- 金额一律转整数分再比：`to_cents('Item total: $129.94') = 12994`，然后逐项 `Σ 单价 == 小计`、`小计 + 税 == 总计`，不比较字符串——字符串比较会把「$0 与 $0.00 的区别」这类排版差异误判成金额错。
- 三个字段分别留空、各断一句完整文案，不写「包含 required」这种模糊条件：站点文案里 `Error:` 前缀与字段名都是可以直接回归的部分。
- 所有断言都带期望值与实际值；等待只等「状态稳定」（元素出现、页面切换），不等「断言成立」。
