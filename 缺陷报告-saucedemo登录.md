# saucedemo 登录缺陷报告（W2·D1 / 2026.12.03）

## 0. 执行范围与结论

- 被测对象：https://www.saucedemo.com/（Swag Labs 演示站，登录页直接给出 6 个账号与统一密码 secret_sauce）
- 环境：Chrome 158.0.8127.36，`--remote-debugging-port=9222 --user-data-dir=D:\qa-practice\.chrome-profile`，CDP 驱动真实点击与截图
- 用例：`SW-LOGIN-001` ~ `SW-LOGIN-012`，12 条全部真跑，**通过 10 / 失败 2 / 阻塞 0**
- 截图：`screenshots/SW-LOGIN-0xx.png`，一条用例一张图
- 与 JD 的最大差别：这里**有明确需求来源**（登录页公开账号清单与统一密码、报错格式固定），所以预期结果可以按规格写死文案。12 条里有 6 条是「文案逐字比对」的用例。

## 1. 缺陷

### DEF-S1-01 visual_user 商品页布局错乱：购物车图标错位、首张商品图被拉伸

- 所属用例：SW-LOGIN-010（P1）
- 前置条件：用 visual_user / secret_sauce 登录，或直接用 standard_user 对照
- 复现步骤：1. 用 visual_user 登录 2. 打开 /inventory.html 3. 与 standard_user 的同页对比购物车图标坐标与商品图尺寸
- 实际结果：
  - 购物车图标 `getBoundingClientRect()` 为 x=1446, y=39, 42×42；standard_user 为 x=1632, y=10, 40×40 —— 图标掉到标题行下方并左移 186px
  - 第一个商品（Sauce Labs Backpack）图片宽 262px，standard_user 同图为 159px，图片被横向拉伸
  - 其余 5 张商品图仍为 159×239，只有首图变形
- 预期结果：同一页面的同类元素坐标与尺寸一致（图标 x≈1632, y≈10；商品图统一 159×239）
- 严重程度 / 优先级：一般（不影响下单功能，但布局重叠影响可读性）/ 中
- 截图：`screenshots/SW-LOGIN-010b.png`（visual_user），对照 `screenshots/SW-LOGIN-001.png`（standard_user）

## 2. 观测项（不是缺陷，但值得记录）

| 编号 | 观测 | 证据 | 结论 |
|---|---|---|---|
| OBS-S1-01 | 用户名前后带空格时**不做 trim**，直接判「不匹配」，提示与其他错密码完全相同 | SW-LOGIN-006 实测：` standard_user ` + secret_sauce → Epic sadface: Username and password do not match any user in this service | 用户无法从提示判断是空格问题；可改为自动 trim 或在提示里点明「用户名不应包含空格」 |
| OBS-S1-02 | 登出后按浏览器后退键，被正确拦截但页面顶部出现红字报错 | SW-LOGIN-011 实测：后退后路径为 /，页面文字含 Epic sadface: You can only access '/inventory.html' when you are logged in. | 安全行为正确（未泄露商品页），体验欠佳：用户只是按了后退却看到报错 |
| OBS-S1-03 | performance_glitch_user 登录后主线程阻塞 5.00 秒：路径约 1 秒就切到 /inventory.html 且已渲染，但页面随后不响应，下一次 JS 往返要 5.00 秒才返回（standard_user 为 0.01 秒），5.16 秒后才恢复 0.02 秒 | SW-LOGIN-009 实测，CDP 逐次计时：perf 首次往返 5.00s、第二次 0.02s；standard 首次 0.01s | 真正的现象不是「加载慢」而是「页面卡死约 5 秒」，用户这 5 秒内点什么都没反应；后续性能用例应同时记「路径切换」和「可交互」两个数 |
| OBS-S1-04 | 登录页文案与我预设的写死文案逐字一致 | SW-LOGIN-002/003/004/005 四条报错与预期完全一致，无一需要改判 | 说明「有需求来源时预期写死」是对的；JD 那些只能写「记录 N」的猜测数字，问题不在写死，而在没有需求来源 |

## 3. 任务要求的 12 条覆盖对照

| 要求 | 用例 |
|---|---|
| 正确登录 | SW-LOGIN-001 |
| locked_out_user | SW-LOGIN-002 |
| 空用户名 / 空密码 | SW-LOGIN-003 / SW-LOGIN-004 |
| 错误密码 | SW-LOGIN-005 |
| 用户名前后空格 | SW-LOGIN-006 |
| 密码大小写 | SW-LOGIN-007 |
| 六账号同一密码是否都能进 | SW-LOGIN-008 |
| performance_glitch_user 登录耗时（记录秒数） | SW-LOGIN-009 |
| visual_user 登录页样式 | SW-LOGIN-010（登录页截图 SW-LOGIN-010a.png，登录后 SW-LOGIN-010b.png） |
| 登出后用浏览器后退键 | SW-LOGIN-011 |
| 登录成功后直接访问 /inventory.html | SW-LOGIN-012 |

## 4. 12 条结果一览

| 用例 | 结果 | 一句话 |
|---|---|---|
| SW-LOGIN-001 | 通过 | standard_user 进入 /inventory.html，6 个商品，耗时 0.07 秒 |
| SW-LOGIN-002 | 通过 | 提示 Epic sadface: Sorry, this user has been locked out. |
| SW-LOGIN-003 | 通过 | 提示 Epic sadface: Username is required |
| SW-LOGIN-004 | 通过 | 提示 Epic sadface: Password is required |
| SW-LOGIN-005 | 通过 | 提示 do not match any user in this service |
| SW-LOGIN-006 | 通过 | 空格不 trim，同样提示不匹配（见 OBS-S1-01） |
| SW-LOGIN-007 | 通过 | 密码大小写敏感，Secret_Sauce 登录失败 |
| SW-LOGIN-008 | 通过 | 5 个账号能进，locked_out_user 被锁 |
| SW-LOGIN-009 | 通过 | 1 秒进商品页但主线程阻塞 5.00 秒，standard_user 往返 0.01 秒 |
| SW-LOGIN-010 | 失败 | 购物车图标错位 + 首图拉伸（DEF-S1-01） |
| SW-LOGIN-011 | 失败 | 后退被拦截但出现红字报错（OBS-S1-02） |
| SW-LOGIN-012 | 通过 | 已登录直接访问 /inventory.html 正常，6 个商品 |
