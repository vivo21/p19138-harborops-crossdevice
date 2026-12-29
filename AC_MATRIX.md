# 验收标准、实现与证据映射

## A. 做题者任务的 AC（题包内部验收）

| 题面 AC | 参考/替代实现位置 | 独立 verifier | 截图证据（`evidence/screenshots/`） |
|---|---|---|---|
| A 三档布局、底部导航、无横向溢出、中文化枚举 | `workspace/dispatch/templates/dispatch/list.html` 响应式覆盖；`static/dispatch/app.css` 三断点；替代解用表格自变换 | `test_01_layout.py` 4 条 | `01-desktop-main`、`03-tablet-main`、`05-phone-main`、`05b-phone-list` |
| B 筛选披露、自动展开、URL 保持、空态、分页 | `views.py` 的筛选/分页上下文；`app.js` disclosure 同步；模板保留表单 GET | `test_02_filter_navigation.py` 6 条 | `04-tablet-filters-open`、`06-phone-filters-open`、`12-phone-empty` |
| C 原生弹窗、全屏/侧栏、焦点进入/循环/Escape/返回 | 模板原生 `<dialog>` 与 `tabindex=-1` 标题；`app.js` `showModal`、`keydown` 焦点循环、`close` 返回触发按钮 | `test_03_dialog_focus.py` 4 条 | `02-desktop-dialog`、`07-phone-dialog` |
| D 流转矩阵、CSRF、并发唯一成功、成功同步、409 保留与重新读取 | `services.py` 行锁与状态机（基线即有）；`views.py` JSON/CSRF 边界；`app.js` `transitionOrder`、`syncOrderNodes`、`retryButton`、toast | `test_04_transition_contract.py` 6 条 | `08-phone-working-updated`、`08b-phone-working-card-toast`、`09-phone-completed`、`10-phone-conflict`、`11-phone-conflict-reread` |
| E 三宽双格式图片、Save-Data 服务端降级、Vary、文件真实尺寸 | 模板 `<picture>` 条件分支；`views.py` 读取 `Save-Data` 并 `patch_vary_headers`；`scripts/generate_assets.py` 生成六个文件 | `test_05_media_savedata.py` 4 条 | `13-phone-savedata` 与正常主图截图 |
| F 紧凑 API 13 字段、ETag/304、缓存头、查询预算 | `services.py` `serialize_order(compact=...)`；`views.py` `surface=field`、两种 ETag 算法、304；`ordered_orders` `select_related` | `test_06_compact_api.py` 4 条 | 以原始响应输出与 `evidence/runs/verifier-reference.txt` 为证据 |
| G 触控 ≥44px、可见焦点、可访问名称、焦点不逃逸 | `app.css` 移动端最小尺寸与焦点样式；模板 label、aria-label、aria-labelledby；`app.js` 焦点循环 | `test_08_accessibility.py` 3 条 + `test_01_layout.py` 的 DOM 断言 | 全部手机截图；`manifest.json` 记录断言 |
| H 无脚本列表/筛选、事件委托、无外部前端、无未捕获错误 | 模板表单原生 GET；`app.js` 单一委托监听与 `DOMContentLoaded` 后置脚本；无 CDN | `test_07_regression.py::test_h_no_javascript_still_lists_and_filters` + 各浏览器测试的 `no_browser_errors` | `12-phone-empty`、全部参考解截图 |

完整测试名和原始结果见 `evidence/runs/verifier-reference.txt` 与
`evidence/runs/verifier-alternative.txt`。截图逐项断言见 `evidence/screenshots/manifest.json`。

## B. 平台对本题包的 AC（交付层面）

| 平台 AC | 交付物 | 证据 |
|---|---|---|
| 1. 任务说明、初始 workspace、参考解、verifier 齐全 | `TASK.md`、`workspace/`、`solutions/reference.patch`、`solutions/alternative.patch`、`verifier/` | `scripts/check_package.py` 包检查；`README.md` 目录表 |
| 2. 环境能独立启动并稳定复现 | `requirements.txt`、`workspace/harborops/settings.py`（仅从 `DATABASE_URL` 取库）、迁移、固定种子、`scripts/run_verifier.py` | `evidence/environment.txt`、`verifier-baseline.txt`、`verifier-reference.txt`、`verifier-alternative.txt` |
| 3. verifier 独立设计复核，覆盖功能/回归/正确性/交互 | `verifier/` 8 个测试模块 35 条；事实硬编码、原始 SQL 并发、真实 Edge 三视口、ETag 响应头 | `verifier/README.md`、`EVIDENCE.md`、`evidence/runs/` |
| 4. 不完整/规避不通过，不同正确实现通过 | baseline 19 失败、evade-1 16 失败、evade-2 4 失败、evade-3 1 失败；reference/alternative 各 35 通过 | `evidence/runs/verifier-*.txt`、`solutions/README.md` |
| 5. 来源与授权说明 | `SOURCE_AND_LICENSE.md`、`LICENSE`、`LICENSE-DATA` | 原创作图脚本 `scripts/generate_assets.py`、虚构种子命令 |

## C. 关键文件

- `TASK.md`：做题者完整题面与 A–H 验收契约。
- `workspace/dispatch/models.py`、`services.py`、`views.py`：数据模型、状态机、筛选分页、紧凑 API 参考实现。
- `workspace/dispatch/templates/dispatch/list.html`、`static/dispatch/app.css`、`app.js`：响应式与交互实现。
- `verifier/test_01_layout.py` … `test_08_accessibility.py`：独立验收，不导入参考解内部函数计算期望值。
- `evidence/screenshots/manifest.json`：15 张真实截图、尺寸、captions、AC 与 sha256。
- `MANIFEST.sha256`：提交后交付文件哈希总表。
