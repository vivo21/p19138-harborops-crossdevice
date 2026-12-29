# 验收标准、实现与证据映射

## A. 做题者任务的 AC（题包内部验收）

> `workspace/` 是初始桌面基线，不是参考解。跨端布局、客户端交互、省流响应与紧凑 API 的参考实现位于
> `solutions/overlays/reference/`、`solutions/overlays/alternative/` 及其生成的 `solutions/*.patch`。

| 题面 AC | 参考/替代实现位置 | 独立 verifier | 截图证据（`evidence/screenshots/`） |
|---|---|---|---|
| A 三档布局、底部导航、无横向溢出、中文化枚举 | `solutions/reference.patch`（独立移动卡片 + 三断点 CSS）；`solutions/alternative.patch`（语义表格重排成卡片） | `test_01_layout.py` 4 条 | `01-desktop-main`、`03-tablet-main`、`05-phone-main`、`05b-phone-list` |
| B 筛选披露、自动展开、URL 保持、空态、分页 | 两个补丁：`dispatch/views.py` 筛选/分页上下文、`app.js` disclosure 同步、`list.html` 的 GET 表单；基线只有桌面内联筛选 | `test_02_filter_navigation.py` 6 条 | `04-tablet-filters-open`、`06-phone-filters-open`、`12-phone-empty` |
| C 原生弹窗、全屏/侧栏、焦点进入/循环/Escape/返回、Asia/Shanghai 窗口、读取失败 | 两个补丁：`list.html` 原生 `<dialog>`、`app.js` `showModal`/焦点循环/`timeZone: Asia/Shanghai`；`workspace` 基线只有桌面抽屉且未固定时区 | `test_03_dialog_focus.py` 7 条 | `02-desktop-dialog`、`07-phone-dialog`、`14-phone-detail-read-failure` |
| D 流转矩阵、CSRF、并发唯一成功、成功同步、409 保留与重新读取 | `workspace/dispatch/services.py` 提供基线行锁/状态机；两个补丁的 `views.py` JSON/CSRF 边界与 `app.js` `transitionOrder`、`syncOrderNodes`、`retryButton`、toast | `test_04_transition_contract.py` 6 条 | `08-phone-working-updated`、`08b-phone-working-card-toast`、`09-phone-completed`、`10-phone-conflict`、`11-phone-conflict-reread` |
| E 三宽双格式图片、Save-Data、Vary、真实文件尺寸 | 两个补丁的 `<picture>` 条件分支、`views.py` 读取 `Save-Data` + `patch_vary_headers`；`scripts/generate_assets.py` 生成六个文件；基线图片不支持省流响应 | `test_05_media_savedata.py` 4 条 | `13-phone-savedata` 与正常主图 |
| F 紧凑 API 13 字段、ETag/304、缓存头、查询预算 | 两个补丁的 `views.py` `surface=field`、ETag/304；`services.py` `serialize_order(compact=...)` 在基线与两个补丁中相同 | `test_06_compact_api.py` 4 条 | 原始响应与测试输出 |
| G 44px 触控、可见焦点、可访问名称、焦点不逃逸 | 两个补丁的 `app.css` 移动端最小尺寸与焦点样式、`list.html` label/aria、`app.js` 焦点循环 | `test_08_accessibility.py` 3 条 + 布局/弹窗断言 | 手机截图与 manifest 断言 |
| H 无脚本列表/筛选、事件委托、无 CDN、无未捕获错误 | `workspace` 基线提供原生 GET 表单；两个补丁的 `app.js` 单一委托监听，无外部框架/字体 | `test_07_regression.py` 的 `test_h_no_javascript_still_lists_and_filters` + 各浏览器测试的 `no_browser_errors` | `12` 与全部参考解截图 |

完整测试名和原始结果见 `evidence/runs/verifier-reference.txt` 与
`evidence/runs/verifier-alternative.txt`。截图逐项断言见 `evidence/screenshots/manifest.json`。

## B. 平台对本题包的 AC（交付层面）

| 平台 AC | 交付物 | 证据 |
|---|---|---|
| 1. 任务说明、初始 workspace、参考解、verifier 齐全 | `TASK.md`、`workspace/`、`solutions/reference.patch`、`solutions/alternative.patch`、`verifier/` | `scripts/check_package.py` 包检查；`README.md` 目录表 |
| 2. 环境能独立启动并稳定复现 | `requirements.txt`、`workspace/harborops/settings.py`（仅从 `DATABASE_URL` 取库）、迁移、固定种子、`scripts/run_verifier.py` | `evidence/environment.txt`、`verifier-baseline.txt`、`verifier-reference.txt`、`verifier-alternative.txt` |
| 3. verifier 独立设计复核，覆盖功能/回归/正确性/交互 | `verifier/` 8 个测试模块 38 条；事实硬编码、原始 SQL 并发、真实 Edge 三视口、ETag 响应头；AI 独立复核记录见 `INDEPENDENT_REVIEW.md`，但第 2 轮审查要求的人类/具备资质独立工程师签批或客户/平台书面豁免尚未取得——**当前阻塞** | `verifier/README.md`、`EVIDENCE.md`、`INDEPENDENT_REVIEW.md`、`evidence/runs/`、任务交接目录 `blocker.md` |
| 4. 不完整/规避不通过，不同正确实现通过 | reference/alternative 各 38 通过；baseline 与三类 evade 的失败数见最新 `evidence/runs/verifier-*.txt` | `evidence/runs/verifier-*.txt`、`solutions/README.md` |
| 5. 来源与授权说明 | `SOURCE_AND_LICENSE.md`、`LICENSE`、`LICENSE-DATA` | 原创作图脚本 `scripts/generate_assets.py`、虚构种子命令 |

## C. 关键文件

- `TASK.md`：做题者完整题面与 A–H 验收契约。
- `workspace/dispatch/models.py`、`services.py`、`views.py`：数据模型、状态机、筛选分页与桌面基线；其中状态机/筛选是题面既有行为的一部分，不是跨端参考解。
- `solutions/overlays/reference/` 与 `solutions/overlays/alternative/`：两套跨端实现源；`solutions/reference.patch` 与 `solutions/alternative.patch` 是实际交付补丁。
- `verifier/test_01_layout.py` … `test_08_accessibility.py`：独立验收，不导入参考解内部函数计算期望值。
- `evidence/screenshots/manifest.json`：16 张真实截图、尺寸、captions、AC 与 sha256。
- `INDEPENDENT_REVIEW.md`：独立复核记录，含受审 commit、命令、原始输出、问题清单、签批与 AI 复核身份限制。
- `MANIFEST.sha256`：提交后交付文件哈希总表。
