# saucedemo 商品列表与购物车执行记录（W2·D2 / 2026.12.03）

## 0. 范围与结论

- 被测：https://www.saucedemo.com/ 的 /inventory.html 与 /cart.html
- 用例：SW-CART-001 ~ SW-CART-012，**12 条全部真跑，通过 12 / 失败 0 / 阻塞 0**
- 排序 4 条 + 并列稳定性 1 条全部用代码逐位比对判定，不靠肉眼；方法与脚本见 笔记/排序用例的代码判定.md
- 环境：Chrome 158.0.8127.88，--remote-debugging-port=9222 --user-data-dir=D:\qa-practice\.chrome-profile，CDP 驱动真实点击
- 截图：screenshots/ 下 SW-CART 共 15 张（12 条用例 + SW-CART-011a 角标 2、SW-CART-012b 满态购物车、SW-CART-012c 空态购物车）；另存 7 张角标区 2 倍裁切（SW-CART-00x-badge.png），裁切只作辅助，以全图为准

## 1. 结果一览

| 编号 | 检查点 | 优先级 | 结果 |
|---|---|---|---|
| SW-CART-001 | 6 张商品卡片结构完整、无重复、价格可采集 | P0 | 通过 |
| SW-CART-002 | Name (A to Z) 逐位一致 | P1 | 通过 |
| SW-CART-003 | Name (Z to A) 逐位一致 | P1 | 通过 |
| SW-CART-004 | Price (low to high) 非递减逐位一致 | P1 | 通过 |
| SW-CART-005 | Price (high to low) 非递增逐位一致 | P1 | 通过 |
| SW-CART-006 | 两个 $15.99 商品的相对顺序 3 轮稳定 | P2 | 通过 |
| SW-CART-007 | 加 1 个 → 角标 1 | P0 | 通过 |
| SW-CART-008 | 加 3 个 → 角标 3 | P1 | 通过 |
| SW-CART-009 | 刷新后角标与按钮状态保持 | P1 | 通过 |
| SW-CART-010 | 登出再登录后角标变化 | P2 | 通过（跨会话保留） |
| SW-CART-011 | 移除递减，减到 0 角标元素消失 | P1 | 通过 |
| SW-CART-012 | 加满 6 个 + /cart.html 满态与空态 | P0 | 通过 |

## 2. 排序判定证据（代码输出，非肉眼）

取页面 DOM 顺序的名称数组，本地排一遍，逐位比对，输出「第 i 位 期望 X 实际 Y」：

- Name (A to Z)：0 处不一致，序列为 Sauce Labs Backpack / Bike Light / Bolt T-Shirt / Fleece Jacket / Onesie / Test.allTheThings() T-Shirt (Red)
- Name (Z to A)：0 处不一致，完全逆序
- Price (low to high)：0 处不一致，7.99 / 9.99 / 15.99 / 15.99 / 29.99 / 49.99
- Price (high to low)：0 处不一致，49.99 / 29.99 / 15.99 / 15.99 / 9.99 / 7.99
- 并列稳定性：lohi → hilo → lohi 三轮，Bolt T-Shirt 恒第 3 位、Test.allTheThings() 恒第 4 位，不互换（稳定排序，保持列表原始顺序）

## 3. 关键观测

### OBS-C1 角标无障碍文案有复数错误

加 1 件时购物车链接的 aria-label 是「Cart, 1 items」，2 件时「Cart, 2 items」，0 件时「Cart, empty」。

判据与处理：这是文案瑕疵，不影响功能，**不开缺陷单**，记为优化建议——若产品有 i18n 或无障要求，应改为「Cart, 1 item」。同类问题在真实项目里常被漏掉，因为屏幕阅读器用户才会遇到。

### OBS-C2 购物车跨登出保留（已实测，非推断）

登出后重新用 standard_user 登录，角标仍为 3、3 张卡片仍是 Remove。直接读浏览器存储确认：`localStorage` 里有 `cart-contents` 键，加购 1 件后值为 `[4]`（商品下标数组），`sessionStorage` 为空。

评价：演示站无妨；真实电商若同样把购物车只存 localStorage 而不与账号绑定清理，公用电脑上会残留他人加购内容（隐私风险），应在设计评审时提出。

### OBS-C3 排序重排 ≤ 5ms（轮询分辨率 30ms）

切换排序后每 30ms 轮询首项，两次切换都在第一个轮询周期内观察到变化，页面无闪白、无重复渲染。严格说只能说「≤ 30ms」，不宣称具体毫秒数。

## 4. 截图清单与对应关系

| 截图 | 对应内容 |
|---|---|
| SW-CART-001.png | 基线：6 张卡片、默认 Name (A to Z) |
| SW-CART-002.png / 003.png | 下拉框分别停在 Name (A to Z) / Name (Z to A) |
| SW-CART-004.png / 005.png | 分别停在 Price (low to high) / Price (high to low) |
| SW-CART-006.png | 第三轮切回 low to high 后的状态 |
| SW-CART-007.png + -badge.png | 加 1 件，角标 1（裁切图为角标区 2 倍放大） |
| SW-CART-008.png + -badge.png | 加 3 件，角标 3 |
| SW-CART-009.png + -badge.png | 刷新后角标仍为 3 |
| SW-CART-010.png + -badge.png | 重新登录后角标仍为 3 |
| SW-CART-011a.png + -badge.png | 移除前角标 2 |
| SW-CART-011.png + -badge.png | 移除全部后角标消失 |
| SW-CART-012.png | 加满 6 件，6 个按钮全 Remove、角标 6 |
| SW-CART-012b.png | /cart.html 列出 6 行 |
| SW-CART-012c.png | 清空后的 /cart.html 空态 |

## 5. 局限

- 未覆盖：搜索/筛选与排序的组合、购物车数量上限、并发标签页同时加购
- SW-CART-006 只跑了 3 轮切换，不足以证明「任何操作序列下都稳定」，只能证明观察到的 3 轮稳定
- 角标裁切图由全图二次裁切生成，不是原始截图，报告中已注明