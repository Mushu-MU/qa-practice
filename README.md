# qa-practice

我的软件测试实践记录，2026.11 起

## 一句话

电商系统测试交付（2026.11–2026.12）：手工用例 45 条 → 接口用例 12 条（三层断言）→ JMeter 性能（含拐点与 15 分钟长稳）→ Selenium 自动化 42 个 test；CI 双向门禁：接口只允许 2 条已登记缺陷失败、UI 只允许 5 条。

**怎么跑**：`pip install -r 接口测试/requirements.txt -r 自动化/requirements.txt`；UI 自动化 `python -m pytest 自动化/tests -q`（需 `CHROMEDRIVER`，默认 `D:/tools/chromedriver/chromedriver-win64/chromedriver.exe`）；接口 `python -m pytest 接口测试 -q`。

**证据在哪**：`证据/`（按轮次分目录，只追加不覆盖）、`screenshots/`（用例编号即文件名）、`执行汇总-W2/W3.md` 与 `缺陷报告-W2/W3/W5.md`。

## 项目概览

8 周软件测试实践，W1–W5 已完成：W1 功能用例设计（76 条）、W2 浏览器真机执行与缺陷复现（36 条 + 9 条预设缺陷复现）、W3 接口测试与 CI（12 条）、W4 性能测试（JMeter + 本地 mock 靶子）、W5 UI 自动化（把 W2 的 36 条功能用例中登录/购物车/结算三段翻译成 Selenium + Page Object，42 个 test；收尾出缺陷报告-W5 与 复盘-W5）。

- 用例：124 条（76 + 36 + 12），全部在 `测试用例-电商V1.xlsx` 的 4 个 sheet 里；数字由 `python 校验用例表.py` 现取，不手写。
- 缺陷：7 条已登记（各带判据与证据路径）——UI 侧 5 条：DEF-S1-01 视觉用户布局错位、SW-LOGIN-011 后退报错、SW-CART-010 会话隔离、DEF-S1-02 空购物车可下单、DEF-S1-03 结算表单写入不全；接口侧 2 条：DEF-API-01 非法枚举被静默接受、DEF-API-02 错误响应回显异常类名。其中 DEF-S1-01/02/03 是站点预设注入，不计个人发现（区分见表 `缺陷报告-W5.md` §0）。
- 提交：以 `git rev-list --count HEAD` 现取为准——数字随提交增长，这里不写死（W1 的教训：写死的数字会变成新的错误）。
- CI：两条工作流——`api-test.yml` 跑 12 条接口用例、`ui-test.yml` 跑 42 个 UI test（12 登录 + 16 购物车〔007 参数化 5 账号〕+ 12 结算 + 013/014 账号级全链路）；都只允许已登记缺陷失败（见下文「CI」）。
- 证据：按轮次分目录（`证据/W3D1/`、`证据/W3D2/`、`证据/W5D1/`~`W5D3/`、`证据/ci-logs/`；W4 性能的 JMeter 结果在 `结果/report-*`），只追加、不覆盖、不手改。

## 目录

| 文件 | 内容 |
|---|---|
| `测试用例-电商V1.xlsx` | W1 交付：76 条功能用例（7 模块，P0 13 条）；W2·D1/D2/D3 在同一 sheet「saucedemo」追加 SW-LOGIN 12 条、SW-CART 12 条、SW-CHECKOUT 12 条；W2·D4 新增 sheet「saucedemo-DEF」9 条预设缺陷复现（对照组法） |
| `笔记/测试基础.md` | 测试定义、七大原则、测试分类、测试流程 |
| `笔记/用例设计方法.md` | 等价类、边界值、场景法、错误推测法、用例八要素 |
| `用例评审记录.md` | 评审清单 + 5 条差用例改写 + 复评（3 条错例、4 处猜测数字、补漏覆盖） |
| `缺陷原始记录.md` | 2 条真实缺陷、6 条观测项（其中 OBS-002 标注未证实）、3 类执行阻塞（含截图与 URL 证据） |
| `W1复盘.md` | 验收自检、5 分钟讲解稿、改进项 |
| `执行报告-saucedemo登录.md` | W2·D1 执行报告：12 条登录用例（通过 10 / 失败 2）+ 预设缺陷复现 DEF-S1-01 + 4 条观测 |
| `笔记/证据强度分级.md` | 截图 / innerText / 归一化 outerHTML 三种判据的强度差异、归一化做法、DEF-S1-02 的三层实证 |
| `笔记/排序用例的代码判定.md` | 排序类用例的三步代码判定法、React 下拉框与价格字符串两个坑、本次实测证据 |
| `执行记录-saucedemo商品与购物车.md` | W2·D2 执行记录：12 条 SW-CART（通过 11 / 失败 1）+ 排序逐位比对证据 + 预期变更记录 |
| `执行记录-saucedemo结算流程.md` | W2·D3 执行记录：12 条 SW-CHECKOUT（通过 11 / 失败 1）+ 金额整数分核算 + 缺陷 DEF-S1-02（空车可下单） |
| `执行记录-saucedemo预设缺陷复现.md` | W2·D4 执行报告：9 条 SW-DEF 对照组复现（预设注入 7 条 / 观测项 2 条），开头含引用声明 |
| `执行汇总-W2.md` | W2 收尾：45 条按模块汇总（通过口径写在表头）、4 条失败处置、9 条复现归类 |
| `缺陷报告-W2.md` | W2 缺陷报告：主表 DEF-S1-02（三层判据）、附录 A DEF-S1-01、附录 B 9 条预设复现索引 |
| `w2复盘.md` | W2 复盘：证据去重、预期先落盘、对照组法边界 + 3 句简历素材与 5 个追问 |
| `笔记/接口测试基础.md` | W3·D1 笔记：HTTP 方法语义、状态码分段、鉴权方式、幂等性、接口用例要素与契约缺口 |
| `接口测试/petstore_api.py` | W3·D1 接口测试脚本（requests），10 条 SW-API，请求与响应原文落盘到 `证据/` |
| `接口测试/test_petstore.py` | W3·D2 pytest 版（fixture + parametrize + 直接 assert），12 条 SW-API；junit 报告 `证据/W3D2/pytest-w3d2.xml` |
| `缺陷报告-W3.md` | W3 缺陷报告：DEF-API-01（枚举校验缺失）、DEF-API-02（异常回显），各四段 + 严重程度理由 |
| `证据/` | 响应原文与聚合证据：`openapi-petstore-v2.json`（契约）、`W3D1/PETSTORE-001..010.json`（手写脚本轮）、`W3D2/PETSTORE-001..012.json` + `W3D2/PETSTORE-evidence.json` + `W3D2/pytest-w3d2.xml`（pytest 轮）；目录规则与时间线见 `证据/说明.md` |
| `执行记录-petstore接口.md` | W3 执行报告：12 条 SW-API（通过 10 / 失败 2）+ 三层判据 + §0.1 勘误 + §7 pytest 重构与一致性对照 + OBS-API-1..6 + 局限 |
| `执行汇总-W3.md` | W3 收尾：三周通过率对照表（W1/W2/W3）、39 条断言与 2 条缺陷的出处、CI 门禁口径 |
| `复盘-W3.md` | W3 复盘：手改证据这个坑、两条原本会写错的结论、6 条可执行规则 + 3 句简历素材与 5 个追问 |
| `screenshots/` | 真机执行截图，命名 `TC编号.png` / `SW编号.png`；一条用例可能不止一张（加 a/b/c 后缀），角标类另存 2 倍裁切图（-badge.png） |
| `性能测试/mock_petstore.py` | 本地 mock petstore（性能测试靶子）：findByStatus 100 条 / 单条与 404 / POST 回显，`--delay-ms` 可注入人为延迟 |
| `性能测试/petstore-plan.jmx` | JMeter 5.6.3 计划（手写未录制）：三个 sampler 共用一条 Response Assertion 200，线程/爬坡/时长走 -J 参数，监听器只留 Aggregate Report |
| `性能测试/汇总性能结果.py` | 读 `结果/report-*/statistics.json` 生成结果表并写 `结果/汇总.json`（含 Little's Law 在途数） |
| `性能测试/汇总压测结果.py` | W4·D2 起的结果汇总器：扫 `结果/report-*/statistics.json`，按目录名解析并发数与 a/b 复测序号，输出全量表 + 复测差表，写 `结果/汇总-全量.json` |
| `性能测试/采样.py` | W4·D2 采样器：psutil 每 5 秒记被测 python 与 JMeter java 的 rss_mb / num_threads / cpu_percent，写 CSV（`--port --seconds --interval --out`） |
| `性能测试/分析长稳.py` | 把 jtl 按分钟分桶算吞吐/P95/P99，并汇总采样 CSV 的 RSS/线程/CPU，输出窗口统计 CSV |
| `执行记录-性能.md` | W4 执行记录：D1 三档并发 + --delay-ms 50 对照组、D2 拐点搜索（1/5/10/20/30 各两轮）与 15 分钟长稳、噪声底与局限 |
| `结果/` | 压测证据：`w4d1-{10,50,100,d50}.jtl.gz`（解压后与原始 .jtl 字节一致）+ `report-*/statistics.json` + `汇总.json` + D2 的 `汇总-全量.json`、`长稳-采样.csv`、`长稳-窗口统计.csv`、`CPU校准-采样.csv`、`CPU校准-窗口统计.csv`；原始 jtl 与 HTML 报告按 .gitignore 不入库，可用 -e -o 重建 |
| `校验用例表.py` | 用例表自检：编号唯一、执行结果非空、截图引用与编号一一对应；截图按「文件数 / 去重后画面数」两个数报 |
| `自动化/` | W5·D1 UI 自动化框架：`conftest.py`（--browser / --base-url、失败截图、driver 函数级隔离）、`pages/` 四个 Page Object（定位优先 data-test；菜单按钮站内无 data-test，退回固定 ID 并在代码里注明）、`tests/test_login.py`（12 条 SW-LOGIN，docstring 第一行写用例编号）、`gate.py`（双向门禁） |
| `自动化/probes/probe_problem_user.py` | DEF-S1-03 复现探针：对 standard_user / problem_user 各跑三种写法（快速 send_keys / 每字符 0.4 秒慢速 / 原生 setter），证明「写入不全」与输入速度无关，而是两个字段绑定写串；结果落 `证据/W5D3/probe-problem-user.json` |
| `脚本存档/` | 早期一次性脚本（`_write_def_sheet.py` 写测试用例表、`_write_petstore_sheet.py` 把预期与实测合并进 petstore sheet），不进 pytest/CI 流程，保留只为可追溯 |
| `证据/ci-logs/` | 早期 CI 的 junit（`ci4-ui-pytest.xml` / `ci5-ui-pytest.xml`），原先散在根目录 `_ci4/`、`_ci5/` |
| 根目录 `_*_expectations.json` | **不是临时文件**：执行前落盘的预期（`_w3d1_expectations.json` 0810cf5、`_w3d2_expectations.json` 8b9996c、`_d4_expectations.json` 915cbde、`_checkout_expectations.json`），每个单独 commit，是「先写预期、后跑执行」的时序证据；执行记录、`接口测试/*.py` 与 `证据/W3D2/PETSTORE-evidence.json` 都按这个名字引用它，改名会切断引用，故保留原名并把 `.gitignore` 的 `_*.json` 只当「未入库的本地文件」用 |
| `自动化/手工vs自动.md` | 12 条手工结果 vs 自动化结果逐条对照（一致 12/12），含 SW-LOGIN-009 两种计时口径为何不同 |
| `证据/W5D1/` | UI 自动化证据：`run-a.xml` / `run-b.xml`（两遍 junit，逐条判定相同）+ `compare.json`（逐例对照表） |

## 提交规范

- 预期先落盘、**单独 commit**；执行结果与截图放第二个 commit（自 2026-12-03 复盘后执行，D4 起强制）。
- 数值、顺序、状态类用例的主证据是脚本输出（`证据/*.json`），截图只证明「发生过」。
- 判据强度：归一化 outerHTML 的 SHA256（页面结构）> body.innerText（可见文本）> 截图（画面）。三者不能互相冒充；完整性判断用 SHA256，不用 MD5；只写部分哈希时标注「前 16 位」。
- 报告里每个数字都要能落到一条脚本输出或一条命令上，不凭记忆写。

## 进度（W1）

- **W1（2026.11.20–11.27）软件测试基础 + 用例设计**
  - 用例表 76 条完成（≥60 条、7 模块、P0 13 条、预期结果全部可判定）
  - 真机执行 28 条：通过 12 / 失败 3 / 阻塞 13，截图 30 张（27 条各 1 张，SEARCH-007/009/010 各 2 张）
    - 登录 9 条、注册 8 条可执行；登录提交被京东「安全验证」滑块拦截 2 条
    - 搜索 10 条 + 购物车 1 条：未登录访问被 302 到登录页（czLogin=1），无法执行
  - 真实缺陷 2 条：注册页空手机号点验证无任何提示（BUG-001）；登录页不做手机号位数前端校验（BUG-002）
  - 其余 48 条依赖测试账号，执行结果标「阻塞：需真机浏览器」，未伪造
  - 待办：拿到测试账号后补加购 / 结算 / 支付 / 售后主流程执行

## 进度（W2）

- **W2·D1（2026.12.03）saucedemo 登录实战**
  - 12 条 SW-LOGIN 用例全部真跑：通过 10 / 失败 2 / 阻塞 0
  - 预设缺陷复现 DEF-S1-01（不是产品 bug，是站点演示用）：visual_user 购物车图标错位（x 1446 vs 1632）、首张商品图被拉伸到 262px
  - 观测：performance_glitch_user 登录后主线程阻塞 5.00 秒（standard_user 0.01 秒）；登出后按后退会看到红字报错

- **W2·D2（2026.12.03）saucedemo 商品列表与购物车**
  - 12 条 SW-CART 用例全部真跑：通过 11 / 失败 1 / 阻塞 0（SW-CART-010 购物车跨登出保留，与「换会话后应为 0」的预期不符，见执行记录 §4）
  - 四种排序全部用代码逐位比对判定（0 处不一致）；两个 $15.99 商品连切 3 轮始终 Bolt 在前，属稳定排序
  - 角标行为：加 1→1、加 3→3、刷新保持、登出再登录仍保持（实测 localStorage 的 cart-contents 为商品下标数组，加 1 件后值为 [4]）
  - 观测：加 1 件时 aria-label 为「Cart, 1 items」（复数错误）；购物车跨登出保留对公用设备是隐私风险

- **W2·D3（2026.12.03）saucedemo 结算全链路**
  - 12 条 SW-CHECKOUT 用例真跑：通过 11 / 失败 1
  - 金额一律换算整数分核算：两单 Σ单价 == Item total、Item total + Tax == Total，差 0 分；反推税率 8%，round(Item total×0.08) 与页面税额两单均 0 分误差
  - 缺陷 DEF-S1-02：空购物车可直接访问 /checkout-step-one.html 并一路走到完成页（$0.00 订单）
  - 观测：同一站点两套错误文案风格（登录页「Epic sadface:」，结算页「Error:」）

- **W2·D4（2026.12.03）saucedemo 预设缺陷复现（对照组法）**
  - 9 条 SW-DEF：预设注入缺陷 7 条（problem_user 3、error_user 2、visual_user 2、performance_glitch_user 1），观测项 2 条（加购、购物车页两组无差异，不成立为缺陷）
  - 每条都在 standard_user（对照）与实验账号上跑同一套操作：只有「对照正常 + 实验异常」才归因
  - 预期执行前单独提交 915cbde，执行结果与截图在之后的提交（git 历史即时序证据）
  - 主证据是脚本输出 证据/SW-DEF-evidence.json；截图 20 个文件按 blob 去重后仅 11 个不同画面（008 的截图与对照完全相同，差异只在耗时）
  - 引用声明：本清单为站点预置缺陷的复现练习，不计入个人发现，不作为对 saucedemo 的产品缺陷主张

- **W2·D5（2026.12.06）W2 收尾：汇总 + 缺陷报告 + 复盘**
  - 45 条 = 功能 36（通过 32 / 失败 4 / 阻塞 0，通过率 88.9%）+ 缺陷复现 9（预设注入 7 / 观测项 2，不计入通过率）
  - 缺陷报告主表 DEF-S1-02（空车可下单，截图 / innerText / 归一化 outerHTML 三层判据），附录 A DEF-S1-01、附录 B 9 条复现索引
  - 复盘写三件事：证据按画面去重、预期先落盘与两次 commit 的改进、对照组法的三种失效场景
  - 面试素材：3 句可写简历的话（每条 ≤40 字带数字）+ 5 个追问
  - 数字核对：`PYTHONIOENCODING=utf-8 python 校验用例表.py` 的输出与本表逐项一致（36 条通过 32/失败 4/阻塞 0；DEF 9 条 7/2）
  - 截图口径已修正：51 个文件 / 40 个不同画面（全局去重；逐模块相加是 42，差的 2 张是跨模块同图，见 执行汇总-W2.md §4.1）。全仓库已跟踪截图 `git ls-files screenshots` = 194（含 1 个 `.gitkeep`，实为 193 张图）/ 114 个不同画面（2026-12-06 按 md5 去重重算，W5 每轮失败截图都留档，见 `证据/说明.md`）；另有 13 张 `_*.png` 探测图在 `screenshots/` 下，被 .gitignore 忽略、不在仓库内

## 进度（W3）

- **W3·D1（2026.12.04）接口测试第一课：petstore**
  - 10 条 SW-API 全部真跑：通过 9 / 失败 1 / 阻塞 0；预期来自 OpenAPI 契约，执行前单独提交 0810cf5
  - 三层判据：状态码（协议层）+ 字段与类型（业务层）+ 写后读回（副作用层）；003/004/005/009 都有第二次请求验证
  - 失败 1 条 SW-API-010：`/pet/findByStatus?status=not-a-status` 返回 200 与空数组，非法枚举被静默接受（缺陷候选 DEF-API-01，P2）
  - 观测 OBS-API-1：`/pet/abc` 的 404 响应体含 `java.lang.NumberFormatException` 与原始输入（信息泄露），因预期只判状态码，不改判定
  - 契约勘误（用户复核指出，见报告 §0.1）：初版误写「/pet 系列 responses 为空、状态码无依据」；实测契约声明 findByStatus 400 Invalid status value、`/pet/{petId}` 400/404、PUT 400/404/405、DELETE 400/404，只有 POST /pet 缺成功码。笔记 §6 与 expectations 的 meta 已改正，断言 37→36、失败 2→1（010 两条断言在 200 时同真同假，属重复计数），created_at 改为提交时刻 18:11:02
  - 主证据是响应原文 JSON，本模块 0 张截图
- **W3·D2（2026.12.04）pytest 重构 + 2 条新用例**
  - 接口测试/test_petstore.py：@pytest.mark.parametrize 驱动 006/008，module 级 autouse fixture 做前置/后置清理并落盘 证据/W3D2/pytest-w3d2-fixtures.json；断言直接 assert
  - junit：tests=12、failures=2、time=41.374（证据/W3D2/pytest-w3d2.xml）；控制台 2 failed, 10 passed —— 12 条用例对应 12 个 test，只引用实测数字
  - 一致性：001–010 的 verdict 与手写脚本逐条相同（对照 git c91af25），断言数 36 = 36
  - SW-API-011：POST /pet 返回 200，契约只声明 405 → 判通过，冲突记 OBS-API-6
  - SW-API-012：GET /pet/abc 返回 404 且 body 含 java.lang.NumberFormatException 与原始入参 → 合法判失败，升级为 DEF-API-02（P2）

## 进度（W4）

- **W4·D1（2026.12.04）性能测试：本地 mock petstore + JMeter**
  - 靶子先选对：不压 `petstore.swagger.io` 公共演示服（全世界在用，压出来的是别人的故障 + 本机噪声），自己起一个完全可控的 mock 服务
  - `性能测试/mock_petstore.py`：Python 标准库 `ThreadingHTTPServer`；`GET /pet/findByStatus?status=available` 返回 100 条、`GET /pet/{id}` 单条（不存在 404）、`POST /pet` 回显请求体；`--delay-ms N` 让每个响应人为睡 N 毫秒
  - 启动：`python 性能测试/mock_petstore.py --port 8080`；要演示「应用慢」加 `--delay-ms 200`
  - JMeter 5.6.3 + Temurin 17（`java -version` / `jmeter -v` 均已跑通）；计划 `性能测试/petstore-plan.jmx` 手写不用录制：Thread Group 线程/爬坡/时长走 `-Jthreads -Jramp -Jduration`，HTTP Request Defaults 指向 `127.0.0.1:${port}`，三个 sampler（findByStatus / 单条 / POST）共用一条 Response Assertion（200），监听器只留 Aggregate Report
  - 命令行：`jmeter -n -t 性能测试/petstore-plan.jmx -Jthreads=10 -Jramp=10 -Jduration=60 -l 结果/w4d1-10.jtl -e -o 结果/report-10`（GUI 里不开 View Results Tree，它本身是瓶颈）
  - 基线实测（`curl -w '%{time_total}'`，本机 loopback，2026-12-04 19:05）：findByStatus 0.002286s、单条 0.001512s、404 0.001445s、POST 0.001611s；`--delay-ms 200` 三次 0.202620 / 0.201580 / 0.201756s——延迟参数确实生效，后面的「应用慢 vs 网络慢」就靠它
  - 三档并发 + 对照组结果（60s / ramp 10s / think time 0，数字全部取自 `结果/汇总.json`，未手算）：

    | 并发 | 条件 | 样本数 | 平均 RT(ms) | P95 | P99 | 错误率 | 吞吐(req/s) |
    |---|---|---|---|---|---|---|---|
    | 10 | delay-0 | 320987 | 1.70 | 3 | 4 | 0.00% | 5356.4 |
    | 50 | delay-0 | 313666 | 8.75 | 18 | 24 | 0.00% | 5233.7 |
    | 100 | delay-0 | 299663 | 18.35 | 40 | 52 | 0.00% | 5001.5 |
    | 50 | delay-50 | 54132 | 50.89 | 52 | 52 | 0.00% | 902.8 |

  - 最高观测吞吐出现在 10 并发：5356.4 → 5233.7 → 5001.5（100 并发反比 10 低 6.6%），延迟 1.70 → 8.75 → 18.35ms 与并发近似成正比，Little's Law 在途 9.1 / 45.8 / 91.8；同机自压（压测端与服务端共享 CPU）下 5.3k 是**端到端观测上限**，不是服务容量；1/5/20/30 的低并发基线由 W4·D2 补测后才谈拐点
  - 瓶颈逐层排除：不是网络（loopback 单请求 1.5–2.3ms）、不是序列化（14KB 的 findByStatus 与 138B 的单条在 10 并发只差 0.16ms）；主要嫌疑是应用进程的每请求固定开销（Python 线程 + GIL），再叠加同机压测的客户端竞争——进程级 CPU 分摊当时无采样脚本、无数据文件，已在 W4·D2 用 `性能测试/采样.py` 重测
  - 对照组 `--delay-ms 50` + 50 并发：平均 50.89ms、P95 52、P99 52（两者完全相等）、吞吐 902.8 —— P95≈P99≈常数 = 只有固定成本、几乎没有排队；而 delay-0 的 50 并发 P95 18 / P99 24 就是排队。判「应用慢」还是「被压垮」看尾巴是否随并发上翘、P95 与 P99 是否分离，不看平均 RT
  - 逐层证据、复现命令与 5 条局限见 `执行记录-性能.md`；证据 `结果/*.jtl.gz` + `结果/report-*/statistics.json` + `结果/汇总.json`
- **W4·D2（2026.12.04）拐点搜索：补 1/5/20/30 并发，每档两次**
  - 修正 D1 三处结论边界：无低并发基线不下拐点结论、删掉两个没有数据文件的 CPU 核数、把「P95 与 P99 相等 = 零排队」写进判据
  - 补测结果（60s / ramp 10s / delay-0，每档两次）：1 并发 3907.4 / 3772.5（差 3.45%）、5 并发 5126.9 / 5180.5（1.05%）、10 并发 5161.0 / 5150.1（0.21%）、20 并发 5117.1 / 5068.8（0.94%）、30 并发 5066.1 / 5050.2（0.31%）；数据 `结果/汇总-全量.json`
  - 读法：1 并发只有 ≈3.8k（Little's Law 在途 0.9，单线程上限），**5 并发起进入平台 5.0k–5.2k**，10 不是拐点；平台期 P95 从 2ms 涨到 11ms 而吞吐不变，说明多出来的并发在排队而不是在干活
  - 噪声底 3.45% 来自 1 并发两轮差；D1 的 5356.4 与 D2 复测 5161.0/5150.1 差 −3.8%，属场次漂移，**不是服务变慢**——以后说「优化了 X%」必须先跟这个噪声底比
- **W4·D2（2026.12.04）15 分钟长稳：看泄漏，不看速度**
  - 负载：21 线程 + 1ms 节拍（按并发折算，ConstantTimer `${__P(pause,0)}`），ramp 10s、duration 900s；实测 3,540,776 样本、**0 错误**、P95 = P99 = 5ms、吞吐 3934.5 req/s（≈峰值的 76%）
  - 分窗（`结果/长稳-窗口统计.csv`，15 行）：首窗 3730.1（含爬坡）→ 第 2 分钟起 3938–3966 → 末窗 3944.2，首末窗 P95 都是 5ms，无单调漂移
  - 采样（`结果/长稳-采样.csv`，132 行）：python RSS 21.5 → 23.2 MB（+1.7 MB，峰值 23.9 MB 出现在中途后回落）、线程数在 22–24 间来回波动（22×78 / 24×34 / 23×9 / 27×4 个采样点，27 只在爬坡前），无单调增长；**JMeter 自身 RSS 116.2 → 796.2 MB（+680 MB）**，说明「有进程在涨」不等于被测服务泄漏，涨的是客户端 JVM 堆
  - CPU 采样曾全为 0，是 `cpu_percent(None)` 每次新建 `Process` 对象的 bug；修复后用同形状 120s 校准（3714.6 / 3798.6 req/s）：python ≈1.08 核、JMeter ≈0.75 核，合计 ≈1.8 核 / 16 核 ≈ 11%（`结果/CPU校准-采样.csv`）
  - 判定按事先写死的判据：RSS 不单调、线程不增、P95 不漂 → 只能写「**15 分钟内未见泄漏迹象**」，不能写「无泄漏」

## 进度（W5）

- **W5·D1（2026.12.05）把 W2 的登录用例变成自动化框架**
  - 12 条 SW-LOGIN 逐条翻译成 pytest + Selenium：10 passed / 2 failed，失败的两条与手工完全一致（SW-LOGIN-010 visual_user 布局、SW-LOGIN-011 后退报错），不是自动化引入的假失败
  - 稳定性口径（不写「flaky 0/12」就完事）：本机 2 轮 `证据/W5D1/run-i.xml` / `run-j.xml` 逐条判定相同（0/12）；同一个用例集在 CI 上曾连续 5 红、每次多一条 008，根因是用例写法（同浏览器删 Cookie + 水合竞态），修复后 2 红 10 绿并连续 3 次绿。也就是说：flaky 的真实记录是「5 红 → 修复 → 稳定绿」，不是「0/12」一个数字
  - 008 的写法改过两次：首版在同一个浏览器里先登录、`delete_all_cookies()`、再登录下一个账号——CI 上稳定让 saucedemo 的登录表单整个消失（连续 5 次红，47466517072 → 47468628767）；改成 `driver_factory` 每个账号一次干净会话后，本地 g/h 两遍逐条一致、CI 转绿。排查过程与诊断输出见 `自动化/手工vs自动.md`「一次真实 flake」
  - 纪律：无 `time.sleep`，全部显式等待；断言用原生 `assert` 并带实际值与期望值；locked_out_user 断言完整文案
  - 手工 vs 自动一致性表 12 行全一致；唯一口径差异是 SW-LOGIN-009 的耗时——手工 CDP 量到「路径 1 秒切换、主线程再堵 5 秒」，自动化里 WebDriverWait 每 0.5s 取一次 current_url，这次远程调用被主线程阻塞，于是轮询感知的切换时间变成 5.085s（见 `自动化/手工vs自动.md`）
  - CI：`.github/workflows/ui-test.yml`（headless chrome + junit + 失败截图 artifact），门禁只允许 010/011 两条已登记缺陷失败；最近一次绿 run：https://github.com/Mushu-MU/qa-practice/actions/runs/47470713345 （`tests=12 failed=2`，2:04）
- **W5·D2（2026.12.05）把 W2 的购物车用例也自动化 + W5·D1 的 6 处修正**
  - 第一段（提交 cdcf3d2）修 6 处：011 死断言改为「先取快照再判定」、009 补对照组断言（比 standard_user 慢 1 秒以上，不再只 print）、补齐全套失败信息、重试口径写成「只重试点击是否生效」、定位纪律改为「data-test 优先，菜单按钮退回固定 ID」、flaky 口径改为「本机 2 轮 0/12 + CI 5 红→修复→3 绿」的真实过程
  - 第二段 `自动化/tests/test_cart.py`：SW-CART-001~012 逐条翻译，页面对像补 `add_to_cart_by_name()` / `badge_count()` / `cart_item_names()` / `remove_all()`；排序 4 条 + 并列稳定性全部用「DOM 顺序 vs sorted() 逐位比对」判定，价格转整数分
  - 007 用 `@pytest.mark.parametrize` 覆盖 5 个可登录账号（locked_out_user 登不进商品页），ids 带账号名；010 跨会话真的拆成「同 profile 删 Cookie」与「全新 profile」两种观测，输出 same_profile=3 / fresh_profile=0，断言保留原预期（0）判失败——与 W2 手工结论一致，没有为变绿改断言
  - 稳定性证据：本机 `证据/W5D2/run-o/1.xml`~`2.xml`（28 个 test = 登录 12 + 购物车 16，两轮 3 failed / 25 passed 且失败集合完全相同，435.90s / 434.39s，`compare-o.json` 的 `verdicts_identical=true`）+ CI 两次独立运行 [47490052867](https://github.com/Mushu-MU/qa-practice/actions/runs/47490052867)（1:56）与 [47490893863](https://github.com/Mushu-MU/qa-practice/actions/runs/47490893863)（1:49）与 [47491715231](https://github.com/Mushu-MU/qa-practice/actions/runs/47491715231)（7:51，这一轮真的触发了 3 次 `CLICKFALLBACK`，判定仍是 3 failed / 25 passed）都门禁通过；`run-k`（未校验点击副作用）、`run-m`（已校验、未等布局稳定）、`run-n`（未加输入回退）是同一套用例的前三版，留作对照
  - 修掉两个 CI 假失败（本机都复现不了，靠截图与日志定位）：
    - run 47478192753：009 挂在 `logout()`，侧边栏滑入动画未结束就点 Logout、坐标打空 → `InventoryPage._wait_settled()` 等 rect 连续两次采样不变再点，009 改成两组各一次干净会话；
    - run 47481275065：007[error_user]/008/009/011/012 全部「等角标超时」。截图显示 008 加 3 件后一个 Remove 都没有、012 六次点击只生效一次——点下去没生效。处置是只给「点击是否生效」加有边界重试（`_click_row_button` 等按钮文案真的变化、`remove_all()` 等行数真的减少），断言与预期一律不动；
    - run 47484639972：同一份代码下一次又红了（206.02s，比绿的那次 68.40s 慢 3 倍），007 的 error/performance/visual 三个账号「点 3 次都没生效」。截图里图片都已加载、按钮还是 Add to cart——这一次定位到布局重排：图片撑开卡片会把「滚动→取坐标→点击」之间的坐标挪走，点击静默打空。处置是 `wait_images_loaded()`（等 6 张图 complete 且 naturalWidth>0）+ 点击前 `scrollIntoView` 与 rect 稳定等待，`run-n` 三轮逐条一致；
    - run 47488526576 / 47488984545 / 47489507300：同一份 `run-n` 代码下一次再红（`10 failed, 18 passed in 399.17s`，007 五个账号全挂）。这次不再猜，直接在失败路径打现场：按钮 rect=[485.5,339,160,34]、中心 (565.5,356)、`innerHeight=757`（完整在视口内），`elementFromPoint(中心)` 命中的就是这颗 BUTTON（没遮挡），DPR=1；但 element click、ActionChains 的 move+click、聚焦后按 ENTER 全部无效，只有 `execute_script('arguments[0].click()')` 一次就生效——那一轮 CI 上真实鼠标/键盘输入被吞了。处置：加购/移除改成「真实点击优先（2 次，每次等 4s 副作用）→ 仍无副作用则 DOM click」，回退时打印 `CLICKFALLBACK[...]` 便于审查计数，断言与门禁一条没动。本机 run-o 两轮与 CI 前两次都没有出现回退；第三次 CI（47491715231，7:51）是慢轮，日志里出现 3 条 `CLICKFALLBACK` 却仍然只挂 3 条已登记缺陷——回退是兜底，触发时日志可见，判定一条没动
  - 一致性表：`自动化/手工vs自动.md` 追加 SW-CART 12 行（11 条通过对齐、010 双方都失败），并写明「自动化的换会话 ≠ 手工的登出重登」这条边界

- **W5·D3（2026.12.06）结算链路 + 缺陷报告 + 复盘（W5 收尾）**
  - 第一段（提交 dbcdd37）修 5 处：购物车 011 的「先等状态成立再断言」改成先取快照再判定、010 断言换序（先断「全新 profile 是 0」那条不会失败的）、012 不再直接摸页面对象的 `driver`（改调 `CartPage.has_continue_shopping()`）、README 的「最新一次绿 run」改成写死 commit 与 run id、`手工vs自动.md` 补一句本机 435s / CI 68s 的墙钟差异原因
  - 第二段 `自动化/tests/test_checkout.py`：SW-CHECKOUT-001~012 逐条翻译，另加 013（problem_user 全链路）与 014（performance_glitch_user 全链路计时）。金额一律转整数分再比（`Σ单价 == 小计`、`小计 + 税 == 总计`），First/Last/Postal 分别留空各断完整文案，不许「先等状态再断状态」，换会话用 `driver_factory`
  - 010 空车下单：W2 手工发现的 DEF-S1-02 第一次变成**可回归**用例——不加商品直接访问 `/checkout-step-one.html`，表单照常渲染，一路走到 `Thank you for your order!`（`cart_items=0 redirected=False`）
  - 新增覆盖抓到 DEF-S1-03：problem_user 结算表单写入不全（First Name 只剩最后一个字符、Last Name 为空），链路在 step-one 就断；与登录 010 的 visual_user 同属站点预设注入。为排除「输入太快丢字符」，另跑 `自动化/probes/probe_problem_user.py`：standard_user 三种写法（快速 send_keys / 每字符 0.4 秒慢速 / 原生 setter）都正确回读，problem_user 三种写法都错，慢速输入时 firstName 的轨迹 `Z → Zh → Zha → Zhan → Zhang` 完整但最终只剩 `n`，原样写值则被搬到 `lastName` 隔壁——是字段绑定写串，不是速度问题（`证据/W5D3/probe-problem-user.json`）
  - 证据：`证据/W5D3/run-r.xml` / `run-s.xml`（42 个 test）两轮均 5 failed / 37 passed，570.89s / 570.52s，`compare-r-s.json` 的 `verdicts_identical=true`；加点击回退层之后又跑两轮 `run-t.xml` / `run-u.xml`（573.35s / 584.52s，同样 5 failed / 37 passed，失败集合完全相同，`compare-t-u.json`，两轮 `CLICKFALLBACK` 计数 0）；全部输入/读取兜底补齐后 `run-v.xml` / `run-w.xml` 两轮（747.43s / 606.13s）仍 5 failed / 37 passed，`compare-v-w.json` 的 `verdicts_identical=true`；结算单独两轮 `checkout-first.xml` / `checkout-second.xml` 留作探索证据
  - 一致性表：`自动化/手工vs自动.md` 追加 SW-CHECKOUT 12 行——11 条通过对齐、010「双方都失败」也算一致
  - 两份文档：`缺陷报告-W5.md`（先分「产品缺陷 / 站点预设注入 / 测试环境·驱动层 / 用例缺陷」四类，`CI 输入层吞点击` 单列一节讲清证据与「不算放水」的理由）、`复盘-W5.md`（五次 CI 假失败逐条「症状→排除法→真因→处置→是否影响判定」，末尾三个面试追问）
  - CI 门禁扩到 5 条（新增 SW-CHECKOUT-010 与 DEF-S1-03）；绿 run 见「UI 自动化」一节
  - 首次 CI（run 47604324417）是红的：42 个 test 里多挂一条 `test_014_performance_glitch_user_full_chain_timing`，报 `TimeoutException` 而没有期望/实际。原因是这条 glitch 路径沿用了 20 秒默认等待，而 `performance_glitch_user` 每个跳转都带 5 秒级延迟，CI 慢轮在 `wait_step('one')` 就超时——属于用例缺陷（不是站点问题），处置是把这条路径的等待放到 90 秒，断言（比 standard 慢 1 秒以上）一条没动；记在 `缺陷报告-W5.md` 第 4 节与 `复盘-W5.md` 第 2 节第 5 条
  - 第二次 CI（run 47605014539）又红了，而且 013/014 双双变成 `checkout_page.py:56 wait_step` 的空消息超时——013 的失败截图停在购物车（两件商品、Checkout 按钮就在眼前），说明是点击被吞、页面没前进，不是「慢」（014 已经给了 90 秒）。处置：把回退层抽成 `自动化/pages/clicking.py::click_effective()`，购物车 Checkout 与结算页 Continue / Finish / Cancel / Back Home 全部走「真实点击最多 2 次、每次等 4 秒副作用 → 仍无效果则 DOM click 一次并打印 `CLICKFALLBACK`」，副作用谓词按按钮分别写死（进 step-one / step-two / 完成页 / 回商品页）；断言、期望、`gate.py` 的 KNOWN 一条未改。这条机制第二次出现的证据在 `缺陷报告-W5.md` 3.4 节

## 说明

用例表 sheet「测试用例」第 1 行为表头，第 2 行起为数据（共 76 条，第 2–77 行），列含义与填写规范见 sheet「填写说明」；sheet「saucedemo」结构相同（9 列），共 36 条（SW-LOGIN-001~012 登录、SW-CART-001~012 商品与购物车、SW-CHECKOUT-001~012 结算）；sheet「saucedemo-DEF」为缺陷复现表，9 列（编号/缺陷标题/实验账号/操作步骤/预期/实际/对照组结果/归类/截图），共 9 条；sheet「petstore」为接口用例表（9 列，12 条 SW-API-001~012），执行结果列末尾指向 `证据/W3D2/PETSTORE-0xx.json`（手写脚本一轮的原始证据在 `证据/W3D1/PETSTORE-0xx.json`，目录规则见 `证据/说明.md`）。用例数、截图数一律以 校验用例表.py 的输出为准，不凭记忆写数字。
## CI

- 工作流：`.github/workflows/api-test.yml`，push 与手动 `workflow_dispatch` 触发；ubuntu-latest + Python 3.11，跑 12 条接口用例，junit 与 `证据/W3D2/` 作为 artifact 上传。
- 首次运行（提交 5149dd6）是**红的**：pytest 退出码 1，原因是 `test_010_invalid_enum` 与 `test_012_error_body_leaks_exception` 这两条已登记缺陷本来就是失败——真实结果，不是环境事故。
- 处置：不加重试掩盖，改成双向门禁（提交 ad9b5e6）。同一个失败的集合被显式登记后，运行转绿。
- 最近一次成功运行：https://github.com/Mushu-MU/qa-practice/actions/runs/47318641061 （`success`）
- 门禁口径：只允许已登记缺陷失败——`test_010_invalid_enum`（DEF-API-01）与 `test_012_error_body_leaks_exception`（DEF-API-02）。出现其它失败会红；这两条哪天不再失败也会红，提醒回来更新缺陷报告与名单。不去重试失败的断言来换绿。

### UI 自动化（`ui-test.yml`）

- 跑 `python -m pytest 自动化/ --junitxml=证据/ui-pytest.xml`（headless chrome），失败截图随 `ui-junit-report` / `ui-failure-screenshots` 两个 artifact 上传；`自动化/gate.py` 解析 junit 做门禁。
- 门禁口径：只允许五条已登记失败——`test_010_visual_user_layout_matches_standard`（SW-LOGIN-010，环境预设缺陷）、`test_011_back_after_logout_shows_no_error`（SW-LOGIN-011，路由守卫兜底文案）、`test_010_cart_not_shared_across_sessions`（SW-CART-010，cart-contents 存在 localStorage，与 W2 手工一致）、`test_010_empty_cart_checkout_is_blocked`（SW-CHECKOUT-010 / DEF-S1-02，空车可下单）、`test_013_problem_user_full_chain`（DEF-S1-03，problem_user 结算表单写入不全）；`gate.py` 的 `KNOWN` 每一条都在注释里写了用例编号与理由。出现其它失败会红，这五条不再失败也会红。
- 一次真实的红（连续 5 次）：首轮 run 47466517072 是 `3 failed / 9 passed`，多出来的那条固定是 008；后续 47467480187、47467759200、47468360968、47468628767 同样红。010（visual 布局）与 011（后退报错）本来就该红，是已登记缺陷；008 是本机从没复现过的假失败。
- 排查：先按「Selenium 认为可点、React 还没水合」给 `submit()` / `logout()` 加「点击→验副作用→没效果重试」——仍红，只是报错变成「点了 3 次都没生效」。加一次性诊断（`goog:loggingPrefs` + title/innerText/根节点数）才看到失败页里 `htmlLen` 从 3294 掉到 1508、登录表单整个消失，只剩页脚。
- 根因与处置：用例在同一个浏览器里先登录 standard_user、`delete_all_cookies()`、再登录下一个账号，「登录视图卸载 + 删 Cookie」让 SPA 停在半渲染状态——本机时序能过、CI 必现。`conftest.py` 新增 `driver_factory`，008 改成每个账号一次干净会话（手工换账号本来也是重开浏览器）。重试的边界写在代码里：只重试「点击是否生效」这一层（`LoginPage.submit` 最多 2 次、`InventoryPage.logout` 最多 3 次，失败信息写明点了几次、每次等了多久），断言本身不重试、不接受模糊条件。
- 转绿：run 47470316587（head d6c9d6d）`2 failed / 10 passed in 164.68s`，`gate.py` 判「仅剩已登记缺陷 SW-LOGIN-010 / SW-LOGIN-011 失败，门禁通过」。全过程与两轮对照（`证据/W5D1/compare-gh.json`）写在 `自动化/手工vs自动.md`。
- W5·D3 第一段改断言后重跑两轮（`证据/W5D3/run-p.xml` 420.39s / `run-q.xml` 416.71s，`compare-p-q.json`）判定不变：仍只有 SW-LOGIN-010 / SW-LOGIN-011 / SW-CART-010 三条失败。
- 截至 commit 3b94d65（2026-12-06）的最后一次绿 run：https://github.com/Mushu-MU/qa-practice/actions/runs/47614452212 ——`5 failed, 37 passed in 252.58s`，`tests=42 failed=5`，门禁判「仅剩已登记缺陷 SW-LOGIN-010 / SW-LOGIN-011 / SW-CART-010 / SW-CHECKOUT-010(DEF-S1-02) / DEF-S1-03 失败，门禁通过」。这一轮日志里有 4 条 `CLICKFALLBACK`（加购两件 / 购物车 Checkout / 结算 Continue）与 1 条 `TYPEFALLBACK[checkout fill_info]`——两条回退通道都在真实 CI 上被触发，失败集合仍与登记表完全一致；013 在同一条日志里的实际值是 `{'firstName': 'San', 'lastName': '', 'postalCode': '100000'}`，仍是 DEF-S1-03 的「站点写入不全/错位」，不是输入层全空。（不写「最新一次」：这词会腐烂，写死 commit 与 run id 才能复核。）
- W5·D3 期间还红过四次，全部已定位并修：run 47604324417（014 的 20 秒默认等待太短，放到 90 秒）、run 47605014539（013/014 的结算按钮点击被吞，抽 `pages/clicking.py` 统一回退）、run 47607866637（仍是 014，顺带补了填表写后读回 + DOM 层写值回退 + stale 元素重找，并把 `wait_step` 的超时改成带实际状态的 AssertionError）、run 47613066799（一条 docs-only 提交把 CI 弄红：009 换完路由立刻读元素抛 `stale element reference`，013 的 `send_keys` 整层被吞导致三个输入框全空。处置：读元素统一走 `pages/clicking.py::find_all_stable()`，013 加 `ensure_delivered=True`（三个框全空才 DOM 写值），断言一条没改；详见 `缺陷报告-W5.md` 3.5 节）。此前 head c6cf155 那次红（run 47481275065，8 失败）是点击被丢弃导致角标超时，处置见上一节与 `自动化/手工vs自动.md`。

## 证据铁律

证据目录只追加，不覆盖，不手改。目录按轮次分：`证据/W3D1/`（手写 requests 脚本轮）、`证据/W3D2/`（pytest 轮）；两套脚本都用 `--outdir` 指定输出目录，换一轮就换目录，永不与上一轮同名覆盖。文件名相同不代表可以覆盖——覆盖一次，证据链就断一次。