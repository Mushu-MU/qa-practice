# saucedemo 结算全链路执行记录（W2·D3 / 2026.12.03）

## 0. 范围与结论

- 被测链路：/cart.html → /checkout-step-one.html → /checkout-step-two.html → /checkout-complete.html
- 用例：SW-CHECKOUT-001 ~ SW-CHECKOUT-012，**12 条全部真跑，通过 11 / 失败 1 / 阻塞 0**
- 金额一律换算成整数分核算，不做浮点比较（29.99 + 9.99 在浮点里是 39.980000000000004）
- 预期先落盘再执行：`_checkout_expectations.json`，SHA256 = b8f4d0e1c2da32b2f487a262122a678886bb3ed695ed5ef6f71d02a66039974e，写入时间 2026-12-03 12:54:54；全部截图与执行结果都在它之后产生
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
- **严重程度 / 优先级**：中（演示站无支付，故不标致命）/ 高（主流程）。
- **不确定性说明**：saucedemo 的预设缺陷是按账号注入的（visual_user 视觉、problem_user 功能等），本例发生在 standard_user 且与账号无关，更像实现缺陷；但站点未公开需求文档，无法 100% 排除「有意保留」，故按缺陷记录并保留此说明。
- **证据**：SW-CHECKOUT-010.png（表单照常渲染）、SW-CHECKOUT-010b.png（$0 概览页）、SW-CHECKOUT-010c.png（完成页）。

## 4. 观测

### OBS-D1 同一站点两套错误文案风格

登录页报错是「Epic sadface: Username is required」，结算页报错是「Error: First Name is required」。功能不受影响，但文案风格不统一，属一致性瑕疵，记为优化建议、不开缺陷单。

### OBS-D2 概览页刷新保持

在概览页整页刷新，路径仍是 /checkout-step-two.html，三项金额字符串完全一致（$29.99 / $2.40 / $32.39）。step-one 未提交的输入在刷新后是否保留未覆盖，见第 6 节。

### OBS-D3 我自己的统计口径错误

第一版脚本用 `querySelectorAll('[data-test=error], .error-message-container')` 数错误节点，同一个节点被两个选择器各命中一次，输出成「两条错误」。改用 `[data-test=error]` 单选择器复核，节点数为 1。结论按 1 条记，避免把「一次只报第一个错误」写成「报了三条」。

## 5. 截图清单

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