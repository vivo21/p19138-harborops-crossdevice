# 实跑证据与复核说明

## 1. 实际环境

完整记录在 `evidence/environment.txt`，本机实读值：

```text
python=3.10.11
platform=Windows-10-10.0.26300-SP0
Django=5.2.20
psycopg=3.3.11
psycopg-binary=3.3.11
pytest=9.2.0
pytest-django=4.14.0
playwright=1.66.1
Pillow=12.3.0
asgiref=3.12.1
sqlparse=0.6.1
git=git version 2.56.0.windows.4
postgresql_server=PostgreSQL 17.6 on x86_64-windows, compiled by msvc-19.44.35213, 64-bit
edge_version=159.0.4402.78
```

数据库是真实 PostgreSQL 17.6，测试使用独立 `test_*` 库，浏览器是实际安装的 Microsoft Edge
159.0.4402.78（Playwright 通过 `channel="msedge"` 启动，无浏览器下载、无 mock 页面）。

## 2. 原始运行结果

统一入口会把 `workspace/` 复制到系统临时目录（Git 工作树之外）、应用并校验候选补丁、
创建测试库、启动真实 Django live server，再运行 `verifier/` 的 38 条测试。原始输出（含命令、退出码与 pytest 输出）
保存在 `evidence/runs/`：

| 候选 | 独立验收 | 退出码 | 原始文件 |
|---|---|---|---|
| baseline | 22 failed / 16 passed | 1 | `evidence/runs/verifier-baseline.txt` |
| reference | 38 passed | 0 | `evidence/runs/verifier-reference.txt` |
| alternative | 38 passed | 0 | `evidence/runs/verifier-alternative.txt` |
| evade-1 | 19 failed / 19 passed | 1 | `evidence/runs/verifier-evade-1.txt` |
| evade-2 | 4 failed / 34 passed | 1 | `evidence/runs/verifier-evade-2.txt` |
| evade-3 | 1 failed / 37 passed | 1 | `evidence/runs/verifier-evade-3.txt` |

题包自带的 10 条可见测试在基线、参考解、替代解三份代码上均通过，原始输出：

```text
evidence/runs/visible-baseline.txt
evidence/runs/visible-reference.txt
evidence/runs/visible-alternative.txt
```

## 2.1 第 1 轮审查缺陷修复对应的证据

- 补丁应用：`scripts/patch_utils.py` 强制临时副本位于 Git 工作树之外，并在 `git apply` 后逐文件
  检查候选专属标记；`run_verifier.py`、`capture_evidence.py`、`collect_evidence.py`、
  `run_visible_tests.py` 共用该入口。`verifier-reference.txt` 中记录的系统路径为
  `%TEMP%\harborops-verify-...`，不是仓库内 `.tmp`；失败时非零退出。
- 时区：reference 与 alternative 的 `formatWindow` 显式使用 `timeZone: "Asia/Shanghai"`；
  `test_03_dialog_focus.py::test_c_dialog_window_uses_asia_shanghai_in_utc_browser` 在 UTC 浏览器中
  校验列表与弹窗均为 06:00–08:00。
- 边界：`test_03_dialog_focus.py` 新增详情请求 500 注入（错误可见、loading 隐藏、重新读取按钮存在）
  与未分配负责人/多行备注检查；`seed_demo.py` 的 BP-261229-06 备注为 4 行 95 字符、负责人为空。
  截图 `14-phone-detail-read-failure-390x844.png` 及 manifest 断言覆盖读取失败状态。
- 目录自述：`AC_MATRIX.md` 已把跨端实现位置改为 `solutions/overlays/...` 与 `solutions/*.patch`，
  并注明 `workspace/` 是桌面基线。
- 独立复核：`INDEPENDENT_REVIEW.md` 记录独立复核子代理对受审 commit `eeaac96` 的 PASS 签批、
  六候选实跑、反向验证、命令与原始输出；复核者为独立 AI 子代理，不是人类工程师签名（限制已写入记录）。
- 公开脱敏（第 2 轮 low 缺陷）：`EVIDENCE.md`、`INDEPENDENT_REVIEW.md` 与 `evidence/runs/verifier-*.txt`
  中的机器临时目录前缀已替换为 `%TEMP%`，文本换行按仓库 LF 规则归一化；命令、测试计数、失败名、
  退出码和结论保持原样。

## 3. 反向验证

`baseline` 是完整可运行的桌面基线，而不是空工程；它只失败在跨端相关行为与新增契约上：
1180px 固定宽度导致 390/1024 溢出、移动筛选无披露、弹窗为固定 420px 窄屏、没有底部导航、
没有 Save-Data、没有 `surface=field`/ETag。

三份规避解分别只破坏一个子系统：

- `evade-1`（仅后端/交互，无响应式样式）：平板/手机无横向溢出、底部导航、筛选披露、全屏弹窗、
  触控尺寸等检查失败；后端与 API 检查仍通过。
- `evade-2`（图片省流伪造）：响应式布局、交互、ETag 均通过，但 WebP/多宽 srcset、Save-Data
  省流页、240w JPEG 与 `Vary: Save-Data` 4 条失败。
- `evade-3`（409 盲目重试）：38 条里仅 1 条失败；冲突时不再保留旧状态与“重新读取”，
  验证了冲突测试能独立抓住乐观锁语义破坏。

标题中的“不完整实现与规避测试不通过”因此有可复现实验支撑，而不是自述。

## 4. 测试有效性

- 期望值来自题面与固定种子事实（27 条、7/7/7/6、时间、负责人、备注、排序），没有用被测实现
  自己生成 golden。
- 并发测试用 8 个线程从独立 Django Client 发起同一版本请求，再通过原始 SQL 读回数据库，
  断言恰好一个 200、七个 409、版本只加一。
- 冲突交互测试先由测试直接用 SQL 模拟另一调度员更新，再从真实浏览器提交旧版本；未使用
  `evade-3` 之类的客户端自动重试。
- 截图由 `scripts/capture_evidence.py` 一条命令重出；每张在 manifest 里绑定真实 DOM
  断言、视口尺寸与 sha256，生成后校验 16 个 sha256 互不相同。

## 5. 截图

16 张真实 viewport 截图为：

```text
01-desktop-main-1440x900.png
02-desktop-dialog-1440x900.png
03-tablet-main-1024x768.png
04-tablet-filters-open-1024x768.png
05-phone-main-390x844.png
05b-phone-list-390x844.png
06-phone-filters-open-390x844.png
07-phone-dialog-390x844.png
08-phone-working-updated-390x844.png
08b-phone-working-card-toast-390x844.png
09-phone-completed-390x844.png
10-phone-conflict-390x844.png
11-phone-conflict-reread-390x844.png
12-phone-empty-390x844.png
13-phone-savedata-390x844.png
14-phone-detail-read-failure-390x844.png
```

manifest 在 `evidence/screenshots/manifest.json`。截图覆盖主视图三断点、筛选展开、任务列表、
详情弹窗三端形态、流转成功/完成终态、409 冲突与恢复、空态、Save-Data 省流态；有状态主张的
画面同时写入断言结果。

## 6. 复现

在仓库根目录准备隔离环境和真实 PostgreSQL 连接后，按 `README.md` 的快速验证段运行即可。核心
入口是 `scripts/run_verifier.py`（隐藏验收）与 `scripts/capture_evidence.py`（截图重出）。
`scripts/collect_evidence.py` 会重跑六候选和可见测试，生成 `evidence/runs/`；它只写本仓库的
证据目录与临时目录，不修改其他任务目录。

## 7. 当前状态

已修复第 1 轮独立审查提出的 5 项缺陷并全量重跑六候选、可见测试、截图与证据；第 2 轮技术复核
确认 `reference` / `alternative` 各 38/38、16 张截图、包检查与链接门禁通过。但第 2 轮审查仍为
**fail**：AC3 要求人类/具备资质的独立工程师签批（或客户/平台书面豁免），现有
`INDEPENDENT_REVIEW.md` 是 AI 独立复核子代理的签批，不能替代人类签批；本会话无人值守且不伪造
人工签名，因此该项为外部阻塞（详见任务交接目录 `blocker.md`）。公开仓库中的本机用户名/临时路径
已脱敏为 `%TEMP%`。没有推送到交付仓库 `main`，没有向 ClawHunt 提交 solution，`finalization.json`
未生成；当前处于阻塞状态，不放行。
