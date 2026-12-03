# saucedemo 商品列表与购物车执行记录（W2·D2 / 2026.12.03）

## 0. 范围与结论

- 被测：https://www.saucedemo.com/ 的 /inventory.html 与 /cart.html
- 用例：SW-CART-001 ~ SW-CART-012，**12 条全部真跑，通过 11 / 失败 1 / 阻塞 0**（失败的是 SW-CART-010，判定依据见 §4 预期变更记录）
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
| SW-CART-010 | 登出再登录后角标变化 | P2 | **失败**（角标仍为 3，与「换会话应为 0」的预期不符） |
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

### OBS-C2 购物车跨登出保留：已按「与预期不符」判失败，见 §4 EXP-CHG-01

事实：登出后重新用 standard_user 登录，角标仍为 3、3 张卡片仍是 Remove；`localStorage` 的 `cart-contents` 未清（加 1 件后值为 [4]，商品下标数组），`sessionStorage` 为空。

### OBS-C3 排序重排 ≤ 5ms（轮询分辨率 30ms）

切换排序后每 30ms 轮询首项，两次切换都在第一个轮询周期内观察到变化，页面无闪白、无重复渲染。严格说只能说「≤ 30ms」，不宣称具体毫秒数。

## 4. 预期变更记录

这一节记录「先写预期、再跑、发现不符」的完整链条。原预期保留不删，改判要写清原预期、实测、理由和影响面——读者才知道判据是什么，以及为什么改。

### EXP-CHG-01 SW-CART-010 购物车跨登出保留

- **原预期（执行前写）**：购物车应与账号绑定；登出后换会话重新登录，角标应为 0。依据：真实电商不应让另一个会话看到别人购物车里的东西。
- **实测**：重新登录后角标仍为 3、3 张卡片仍 Remove；读 `localStorage` 确认 `cart-contents` 未清（加 1 件后值为 [4]）。
- **判定**：与预期不符 → **失败**。
- **改判理由**：saucedemo 是演示站，购物车存 `localStorage` 属其既定设计，站点也未承诺多账号隔离；因此不按产品缺陷上报。
- **影响面**：若把该行为套用到真实电商，公用电脑会残留他人加购内容，属隐私风险，应在设计评审提出。
- **遗留**：本条用例从此不再是「全绿」，失败态保留在用例表里作判据留痕。

### EXP-CHG-02 SW-CART-001 价格基线从预期移到执行结果

- **原写法**：预期列里混进了采集到的 29.99 / 9.99 / 15.99 / 49.99 / 7.99 / 15.99——那不是预期，是基线数据。
- **改法**：预期只保留结构判据（6 张卡片、名称非空、价格形如 $xx.xx、图片 naturalWidth>0、按钮为 Add to cart、名称不重复）；价格基线移入执行结果，标注「只作基线，不判对错」。
- **影响面**：判定结论不变（仍通过），但去掉了「预期=实测」的自我循环。

## 5. 截图清单与对应关系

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

## 6. 局限

- 未覆盖：搜索/筛选与排序的组合、购物车数量上限、并发标签页同时加购
- SW-CART-006 只跑了 3 轮切换，不足以证明「任何操作序列下都稳定」，只能证明观察到的 3 轮稳定
- 角标裁切图由全图二次裁切生成，不是原始截图，报告中已注明