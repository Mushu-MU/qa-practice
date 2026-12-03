# saucedemo 结算全链路执行记录（W2·D3 / 2026.12.03）

## 0. 范围与结论

- 被测链路：/cart.html → /checkout-step-one.html → /checkout-step-two.html → /checkout-complete.html
- 用例：SW-CHECKOUT-001 ~ SW-CHECKOUT-012，**12 条全部真跑，通过 11 / 失败 1 / 阻塞 0**
- 金额一律换算成整数分核算，不做浮点比较（29.99 + 9.99 在浮点里是 39.980000000000004）
- 预期先落盘再执行：`_checkout_expectations.json`，SHA256 = b8f4d0e1c2da32b2f487a262122a678886bb3ed695ed5ef6f71d02a66039974e，写入时间 2026-12-03 12:54:54；全部截图与执行结果都在它之后产生
- **证据链缺口（自查，2026-12-03 13:10）**：本轮把预期文件与 15 张截图、本报告放进了同一个 commit 906d871（12:57）。git 层面就无法自证「预期先于执行」了——任何人都能改完预期再一起提交，声明的证明力归零，只剩文件 mtime（预期 12:54:54）。**从 D4 起改为两次 commit**：先只提交预期文件，跑完再提交结果，见 README 的「提交规范」。
- **主证据（脚本判据）**：`证据/SW-CHECKOUT-evidence.json`，由 `采集结算证据.py` 在 2026-12-03 13:10 重放全流程生成；金额、错误节点数、刷新前后字符串、完成页 innerText 哈希都在里面。截图只作「发生过」的辅助证据。
- 环境：Chrome 158.0.8127.88，CDP 9222，账号 standard_user / secret_sauce

## 1. 结果一览

| 编号 | 检查点 | 优先级 | 结果 |
|---|---|---|---|
| SW-CHECKOUT-001 | Checkout 入口跳转与表单字段 | P0 | 通过 |
| SW-CHECKOUT-002 | First Name 空 → 拦截 + 报错 | P1 | 通过 |
| SW-CHECKOUT-003 | Last Name 空 → 拦截 + 报错 | P1 | 通过 |
| SW-CHECKOUT-004 | Postal Code 空 → 拦截 + 报错 | P1 | 通过 |
| SW-CHECKOUT-005 | 三项全空 → 只报第一个 | P1 | 通过 |
| SW-CHECKOUT-006 | 合法输入 → 概览页 | P0 | 通过 |
| SW-CHECKOUT-007 | 1 件商品金额核算 | P0 | 通过 |
| SW-CHECKOUT-008 | 6 件商品金额核算 + 税率反推 | P0 | 通过 |
| SW-CHECKOUT-009 | Cancel 回列表且购物车保留 | P1 | 通过 |
| SW-CHECKOUT-010 | 空购物车直接访问结算入口 | P0 | **失败**（未被拦，可完成下单） |
| SW-CHECKOUT-011 | Finish → 完成页 → 返回 → 购物车清空 | P0 | 通过 |
| SW-CHECKOUT-012 | 概览页刷新后状态保持 | P1 | 通过 |

## 2. 金额核算明细（007 / 008，单位：分）

| 项目 | 007（1 件） | 008（6 件） |
|---|---|---|
| Σ购物车单价 | 2999 | 12994 |
| Item total | 2999 | 12994 |
| Tax | 240 | 1040 |
| Total | 3239 | 14034 |
| Σ单价 − Item total | **0** | **0** |
| Item total + Tax − Total | **0** | **0** |
| Tax ÷ Item total（反推） | 0.080027 | 0.080037 |
| round(Item total × 8%) − Tax | **0** | **0** |

结论：税率 8%，税额 = round(Item total × 0.08)，四舍五入到分；两单误差都是 0 分。

关于那两个反推值：0.080027 与 0.080037 不是两个税率，是同一个 8% 在「分位取整」后回算出的偏差（240/2999、1040/12994）。如果直接把 0.080027 当作税率去乘下一个订单，会得到 0.01 级别的假误差——这正是必须先用整数分、再反推、最后用反推值验证新样本的原因。

顺带验证了浮点的坑：29.99 + 9.99 在 JS 里是 39.980000000000004；换成 2999 + 999 = 3998 分，比较结果干净。

## 3. 缺陷 DEF-S1-02 空购物车可直接结算并完成下单

- **现象**：购物车为空时直接访问 /checkout-step-one.html，结算表单照常渲染；填入 Zhang / San / 100000 后进入概览页，三项金额全为 0（Item total $0、Tax $0.00、Total $0.00）；再点 Finish 直接到达 /checkout-complete.html，显示「Thank you for your order!」。
- **前置条件**：standard_user 已登录，localStorage 无 cart-contents（购物车为空）。
- **复现步骤**：1. 清空购物车 2. 地址栏访问 https://www.saucedemo.com/checkout-step-one.html 3. 填三项信息点 Continue 4. 在概览页点 Finish。
- **实际结果**：未被拦截，订单以 0 元完成。
- **预期结果**：没有商品时不应能进入结算；若直接访问 URL，应重定向回 /cart.html 或提示购物车为空。
- **影响**：真实电商中会产生 0 元订单、绕过商品与库存校验、污染订单表，也可被脚本批量刷单。
- **加重情节（三层判据，分开写，强度不同）**：
  - 截图 SHA256 相同（SW-CHECKOUT-010c.png 与 SW-CHECKOUT-011.png 同为 69225 字节，SHA256 前 16 位均为 0fafe9033c35c77c）：只证明**用户看到的画面相同**。
  - body.innerText 的 SHA256 相同（长度 276，SHA256 前 16 位均为 71367261216b859f）：只证明**可见文本相同**；它依赖布局，display:none 的元素被排除，属性、结构与隐藏字段全都看不见。
  - document.documentElement.outerHTML 归一化后的 SHA256 相同（10991 字符，SHA256 前 16 位均为 4afd057d45e21c06）：证明**页面结构相同**，这是三层里最强的一条。
  - 三层都相同，才能说：空车订单的完成页与正常订单的完成页，在用户可见画面、可见文本、页面结构上完全一致，没有商品或金额信息可以用来区分。
- **严重程度 / 优先级**：中（演示站无支付，故不标致命）/ 高（主流程）。
- **不确定性说明**：saucedemo 的预设缺陷是按账号注入的（visual_user 视觉、problem_user 功能等），本例发生在 standard_user 且与账号无关，更像实现缺陷；但站点未公开需求文档，无法 100% 排除「有意保留」，故按缺陷记录并保留此说明。
- **证据**：SW-CHECKOUT-010.png（表单照常渲染）、SW-CHECKOUT-010b.png（$0 概览页）、SW-CHECKOUT-010c.png（完成页）。 脚本判据见 `证据/SW-CHECKOUT-evidence.json` 的 SW-CHECKOUT-010 段（form_rendered / path_after_continue / money / complete_identical_to_normal）。

## 4. 观测

### OBS-D1 同一站点两套错误文案风格

登录页报错是「Epic sadface: Username is required」，结算页报错是「Error: First Name is required」。功能不受影响，但文案风格不统一，属一致性瑕疵，记为优化建议、不开缺陷单。

### OBS-D2 概览页刷新保持

在概览页整页刷新，路径仍是 /checkout-step-two.html，三项金额字符串完全一致（$29.99 / $2.40 / $32.39）。step-one 未提交的输入在刷新后是否保留未覆盖，见第 6 节。

### OBS-D3 我自己的统计口径错误

第一版脚本用 `querySelectorAll('[data-test=error], .error-message-container')` 数错误节点，同一个节点被两个选择器各命中一次，输出成「两条错误」。改用 `[data-test=error]` 单选择器复核，节点数为 1。结论按 1 条记，避免把「一次只报第一个错误」写成「报了三条」。

## 5. 截图清单（辅助证据）

截图证明「这件事发生过」，正确性由脚本输出判定。数值、顺序、状态类的用例（007、008、010、012），主证据都在 `证据/SW-CHECKOUT-evidence.json`，截图只用来让人一眼看到当时在哪个页面。

| 截图 | 对应内容 |
|---|---|
| SW-CHECKOUT-001.png | 结算第一步表单（三项输入 + Continue） |
| SW-CHECKOUT-002.png | First Name 缺失报错 |
| SW-CHECKOUT-003.png | Last Name 缺失报错 |
| SW-CHECKOUT-004.png | Postal Code 缺失报错 |
| SW-CHECKOUT-005.png | 三项全空时的单条报错 |
| SW-CHECKOUT-006.png | 概览页（1 件商品） |
| SW-CHECKOUT-007.png | 概览页金额：$29.99 / $2.40 / $32.39 |
| SW-CHECKOUT-008.png | 概览页金额：$129.94 / $10.40 / $140.34（6 件） |
| SW-CHECKOUT-009.png | Cancel 后回到列表，角标仍为 6 |
| SW-CHECKOUT-010.png | 空购物车仍渲染结算表单 |
| SW-CHECKOUT-010b.png | 空车概览页：$0 / $0.00 / $0.00 |
| SW-CHECKOUT-010c.png | 空车也能走到完成页 |
| SW-CHECKOUT-011.png | 完成页 Thank you for your order! |
| SW-CHECKOUT-011b.png | 返回列表后角标消失 |
| SW-CHECKOUT-012.png | 概览页刷新后金额不变 |

## 6. 局限

- 未覆盖：多标签页并发结算、后退键、支付与库存（站点无）、优惠券与运费
- 金额核算只有两个样本（1 件、6 件），未构造「单价末位为奇数分」的极端四舍五入边界
- 空车下单只验证了 standard_user 一个账号，未验证其他五个账号是否有额外拦截
- 未验证 cart-contents 被人为篡改（例如塞入不存在的商品下标）时的表现

## 7. 复核采集（2026-12-03 13:10，补脚本判据）

脚本：`采集结算证据.py`；输出：`证据/SW-CHECKOUT-evidence.json`；采集时间：2026-12-03 13:10:13。

### 7.1 012 刷新前后逐字比对（判定依据是这张表，不是截图）

| 比对项 | 刷新前 | 刷新后 | 相等 |
|---|---|---|---|
| 路径 | /checkout-step-two.html | /checkout-step-two.html | 是 |
| Item total 文本 | Item total: $29.99 | Item total: $29.99 | 是 |
| Tax 文本 | Tax: $2.40 | Tax: $2.40 | 是 |
| Total 文本 | Total: $32.39 | Total: $32.39 | 是 |
| 结算摘要 HTML 的 SHA1 | f30477864f2a97dceb38ba5d413b6b580f599bce | f30477864f2a97dceb38ba5d413b6b580f599bce | 是 |

结论：5 项全等，判定「刷新后路径与三项金额不变」。截图 SW-CHECKOUT-006/007/012 三张同为 77603 字节、SHA256 前 16 位均为 aadf4bc36277e911（三张完全一致）——因为它们就是同一个画面，单看截图判断不出 012 到底刷没刷新过。这就是「数值/状态类用例主证据必须是脚本输出」的由来。

### 7.2 007 / 008 复核数值（单位：分）

| 项目 | 007 | 008 |
|---|---|---|
| 购物车件数 | 1 | 6 |
| Σ单价 | 2999 | 12994 |
| Item total | 2999 | 12994 |
| Tax | 240 | 1040 |
| Total | 3239 | 14034 |
| Σ单价 − Item total | 0 | 0 |
| Item total + Tax − Total | 0 | 0 |
| Tax ÷ Item total | 0.080027 | 0.080037 |
| round(Item total×8%) − Tax | 未构造（1 件只做算术核对） | 0 |

### 7.3 010 完成页与正常完成页：三层判据

| 判据层级 | 正常下单（011） | 空车下单（010） | 相同 | 能证明什么 |
|---|---|---|---|---|
| 截图文件 | 69225 字节，SHA256 前 16 位 0fafe9033c35c77c | 69225 字节，SHA256 前 16 位 0fafe9033c35c77c | 是 | 用户看到的画面相同 |
| body.innerText | 276 字符，SHA256 前 16 位 71367261216b859f | 276 字符，SHA256 前 16 位 71367261216b859f | 是 | 可见文本相同（display:none 的不算） |
| documentElement.outerHTML（归一化） | 10991 字符，SHA256 前 16 位 4afd057d45e21c06 | 10991 字符，SHA256 前 16 位 4afd057d45e21c06 | 是 | 页面结构相同（最强） |

归一化口径：取 `document.documentElement.outerHTML`，去掉 React 注入的 `data-reactroot` 属性，其余原样（不改空白、不改 id）。本轮该属性没有出现，所以归一化前后长度一致（10991），未归一化的 outerHTML SHA256 也相同。脚本：`采集完成页DOM证据.py`；输出：`证据/SW-CHECKOUT-complete-page-dom.json`。

三种判据不能互相冒充：截图是像素快照，innerText 只有可见文本，只有 outerHTML 才是页面结构。完整性判断一律用 SHA256，不用 MD5；哈希只写部分值时标注「前 16 位」，避免被当成完整值。

### 7.4 复核与原执行的口径差异

- 009：本轮是在购物车只有 1 件时点 Cancel（原执行是 6 件），实测角标 1 → 1、购物车未清，结论不变。
- 本轮数值全部由脚本直接落 JSON，未手工抄写；文中数字与 JSON 一一对应。
