# p19138 独立复核记录（Round 2）

## 0. 签批摘要

- **签批结论：PASS**（最终受审 commit `eeaac96b4b74dcedb680e9bc5d68d7944bc4ba50`）。第 1 轮 5 项缺陷均已实质修复；初轮复核在 `eb95a5b` 上发现 1 项低严重度 R3 自述不一致（`evidence/README.md:8-9` 仍写 35 条 / 15 张，实际为 38 条 / 16 张），当时签批 FAIL；实现方以 `eeaac96` 只改该文档两行并重生成 `MANIFEST.sha256`，本轮独立复核 diff、包检查与受跟踪树残留自述均通过，签批改为 PASS。代码/测试/补丁未变，故初轮六候选实跑结果继续有效。
- **独立复核执行者：independent-reviewer 子代理（AI，非实现会话）**。不是人类工程师，不冒充人类工程师签名；若平台把 AC3 的“工程师”严格限定为人类执业工程师，须由人类工程师补签。
- **复核完成时间：初轮 2026-12-29T12:53:35+08:00；文档修复复核 2026-12-29T12:56:02+08:00（Asia/Shanghai）**
- **受审 commit：`eeaac96b4b74dcedb680e9bc5d68d7944bc4ba50`**（相对上一受审代码提交 `eb95a5bed35a05ee53a92f5d69489b7abc94ac30` 仅 `evidence/README.md` 与 `MANIFEST.sha256` 变化）
- **受审分支：`review-p19138`**
- **复核范围：** 题包仓库 `D:\ClawHunt\deliverables\p19138-harborops-crossdevice` 当前 checkout；对第 1 轮审查报告的 5 项缺陷做独立复现，对 verifier 设计、两套实现、边界用例、补丁应用入口、种子与文档一致性做独立检查。本轮不访问 ClawHunt 平台 API，不修改平台状态，不提交/推送，不写 `review.json`/`review.md`/`finalization.json`。

---

## 1. 执行者身份与复核边界

- 执行者是 lead 委派的独立复核子代理，在独立上下文中工作；不是本轮代码作者，也不是实现会话成员。
- 只修改了本文件 `INDEPENDENT_REVIEW.md`。没有修改仓库中任何其他文件；没有运行 `collect_evidence.py`、`capture_evidence.py`、`run_visible_tests.py`，没有重写任何证据或截图。临时测试文件全部放在系统临时目录（`C:\Users\Hzj\AppData\Local\Temp\...`），不在仓库内。
- 没有调用任何会改变平台状态的接口。本报告是 AI 独立工程复核记录，不构成人类工程师签批。

---

## 2. 复核方法（先行阅读，未把执行方结论当事实）

先完整读取 `D:\ClawHunt\CLAWHUNT-SOP.md`（536 行），再读取第 1 轮审查原文 `review.json`、`review.md`；随后自行读取以下仓库原文与代码：

- 项目说明：`README.md`、`TASK.md`、`verifier/README.md`、`EVIDENCE.md`、`AC_MATRIX.md`、`SOURCE_AND_LICENSE.md`、`solutions/README.md`、`workspace/README.md`、`evidence/README.md`。
- verifier 代码：`verifier/conftest.py`、`verifier/helpers.py`、`verifier/test_01_layout.py` 至 `verifier/test_08_accessibility.py`（全部 8 个测试模块）。
- 脚本：`scripts/run_verifier.py`、`scripts/patch_utils.py`、`scripts/collect_evidence.py`、`scripts/run_visible_tests.py`、`scripts/capture_evidence.py`、`scripts/build_patches.py`、`scripts/check_package.py`、`scripts/check_manifest.py`。
- workspace 与解：`workspace/dispatch/management/commands/seed_demo.py`、`workspace/dispatch/tests/test_baseline.py`；`solutions/overlays/reference/.../app.js` 的 `formatWindow` 段与全部候选 overlay 的标记 grep；`solutions/overlays/alternative/.../app.js` 全文；`solutions/*.patch` 中的 `timeZone` grep。
- 证据：`evidence/runs/verifier-reference.txt`、各候选 run 的 summary；`evidence/screenshots/manifest.json`；实际打开查看了 `13-phone-savedata-390x844.png` 与 `14-phone-detail-read-failure-390x844.png`。
- 对执行方 `README.md`/`EVIDENCE.md` 中的结论只作为“待核对的自述”，下列事实均来自我自行读代码后执行的命令，而非照抄。

上述阅读完成后，才按题面与第 1 轮缺陷清单设计复跑与反向验证。

第二轮（文档修复复核）收到 lead 通知后，自行执行：`git rev-parse HEAD`、`git status --short`、`git diff --name-only eb95a5b..eeaac96`、`git diff --stat`、`git diff -- evidence/README.md`、`scripts/check_manifest.py`、`scripts/check_package.py`、`git grep -n -E '35 条|15 张|35 passed|35/35' -- .`、`git check-ignore -v .tmp`，并读取修正后的 `evidence/README.md`。没有只信“已修复”的说明。

---

## 3. 执行的命令与关键原始输出

3.2–3.11 的实跑发生在 `eb95a5b`；3.12 的文档修复复核发生在 `eeaac96`。`git diff` 已证明两者之间没有代码/测试/补丁/证据运行文件变化。均使用系统当前虚拟环境 `.venv\Scripts\python`。环境由统一入口打印为：Python 3.10.11、Django 5.2.20、psycopg 3.3.11、pytest 9.2.0、pytest-django 4.14.0、Playwright 1.66.1、Pillow 12.3.0、browser=msedge。真实 PostgreSQL 与 Headless Edge 均由 pytest/Playwright 实际使用。

### 3.1 仓库状态

```text
> git rev-parse HEAD
eb95a5bed35a05ee53a92f5d69489b7abc94ac30

> git status --short
（无输出，工作树干净）

> git branch --show-current
review-p19138
```

### 3.2 `reference` 候选（文档入口，Git 仓库内执行）

```text
> .venv\Scripts\python scripts/run_verifier.py --candidate reference -- -q --tb=line
verifier-environment python=3.10.11 django=5.2.20 psycopg=3.3.11 pytest=9.2.0 pytest-django=4.14.0 playwright=1.66.1 pillow=12.3.0 browser=msedge
applied-patch=reference.patch
candidate=reference workspace=C:\Users\Hzj\AppData\Local\Temp\harborops-verify-reference-_tf8q1vb\app
......................................                                   [100%]
38 passed in 50.38s
verifier-exit-code=0
```

原始输出另存于系统临时目录（不在仓库内）：`C:\Users\Hzj\AppData\Local\Temp\p19138-r2-reference.txt`；`EXIT=0`。

### 3.3 `alternative` 候选

```text
> .venv\Scripts\python scripts/run_verifier.py --candidate alternative -- -q --tb=line
verifier-environment python=3.10.11 django=5.2.20 psycopg=3.3.11 pytest=9.2.0 pytest-django=4.14.0 playwright=1.66.1 pillow=12.3.0 browser=msedge
applied-patch=alternative.patch
candidate=alternative workspace=C:\Users\Hzj\AppData\Local\Temp\harborops-verify-alternative-8lv7tozy\app
......................................                                   [100%]
38 passed in 51.61s
verifier-exit-code=0
```

原始输出：`C:\Users\Hzj\AppData\Local\Temp\p19138-r2-alternative.txt`；`EXIT=0`。

### 3.4 `baseline` 候选

```text
> .venv\Scripts\python scripts/run_verifier.py --candidate baseline -- -q --tb=line
candidate=baseline workspace=C:\Users\Hzj\AppData\Local\Temp\harborops-verify-baseline-awig6no4\app
...
22 failed, 16 passed in 145.43s (0:02:25)
verifier-exit-code=1
```

关键失败类：`test_06_compact_api.py` 4 条、`test_01_layout.py` 平板/手机布局、`test_02_filter_navigation.py` 手机筛选与底部导航、`test_03_dialog_focus.py` 7 条交互、`test_04_transition_contract.py` 2 条浏览器流转、`test_05_media_savedata.py` 3 条、`test_08_accessibility.py` 2 条。原始输出：`C:\Users\Hzj\AppData\Local\Temp\p19138-r2-baseline.txt`；`EXIT=1`。

### 3.5 三类规避解

```text
> .venv\Scripts\python scripts/run_verifier.py --candidate evade-1 -- -q --tb=line
applied-patch=evade-1.patch
candidate=evade-1 workspace=C:\Users\Hzj\AppData\Local\Temp\harborops-verify-evade-1-9bc5r5eq\app
...
19 failed, 19 passed in 85.81s (0:01:25)
verifier-exit-code=1
```

```text
> .venv\Scripts\python scripts/run_verifier.py --candidate evade-2 -- -q --tb=line
applied-patch=evade-2.patch
candidate=evade-2 workspace=C:\Users\Hzj\AppData\Local\Temp\harborops-verify-evade-2-hj1xajla\app
...
4 failed, 34 passed in 43.83s
verifier-exit-code=1
```

```text
> .venv\Scripts\python scripts/run_verifier.py --candidate evade-3 -- -q --tb=line
applied-patch=evade-3.patch
candidate=evade-3 workspace=C:\Users\Hzj\AppData\Local\Temp\harborops-verify-evade-3-9imfm8bd\app
...
1 failed, 37 passed in 50.88s
verifier-exit-code=1
```

定向失败名（与预期一致）：

- `evade-1`：`test_a_desktop_table_and_sidebar`（桌面出现 20 个可见 `data-order-id`，期望 10）、`test_a_tablet_two_column_blocks_without_sidebar`、`test_a_phone_single_column_and_bottom_nav`、`test_02` 4 条、`test_03` 7 条、`test_04` 2 条、`test_07_regression.py::test_h_no_javascript_still_lists_and_filters`、`test_08` 2 条，共 19 条。
- `evade-2`：`test_05_media_savedata.py` 的 4 条（`test_e_normal_picture_variants_are_valid_files`、`test_e_save_data_lite_mode_is_server_rendered`、`test_e_browser_uses_webp_variant_in_normal_mode`、`test_e_browser_save_data_page_uses_240_jpeg`），共 4 条。关键输出含 `assert 'save-data' in 'cookie'`、`assert 'full' == 'lite'`。
- `evade-3`：`test_04_transition_contract.py::test_d_browser_conflict_preserves_state_then_allows_reread`，失败原文 `AssertionError: assert '任务已被其他调度员更新，请刷新后重试' in '不能从「作业中」变为「作业中」'`。

原始输出分别位于 `C:\Users\Hzj\AppData\Local\Temp\p19138-r2-evade-1.txt`、`...-evade-2.txt`、`...-evade-3.txt`；三者 `EXIT=1`。

### 3.6 包与清单校验（只读脚本）

```text
> .venv\Scripts\python scripts\check_manifest.py
checked=120 bad=0
MANIFEST_EXIT=0

> .venv\Scripts\python scripts\check_package.py
required_files=47 screenshots=16 distinct_hashes=16 scanned_text_files=91 banned_tokens=0
package-check=PASS
PACKAGE_EXIT=0
```

### 3.7 独立验证 `scripts/patch_utils.py`（全部在系统临时目录）

在临时目录复制 workspace 后，自行调用 `apply_patch_with_assertions`：

```text
TEMP= C:\Users\Hzj\AppData\Local\Temp\p19138-review-patch-bmgm02ks
WORKTREE_GUARD=RAISED RuntimeError temporary candidate must be outside any Git worktree; git resolved top-level C:/Users/Hzj/AppData/Local/Temp/p19138-review-patch-bmgm02ks/gitapp
APPLY_OUTSIDE_GIT=OK
MARKER_CHECK=NOT_TRIGGERED
BAD_PATCH=RAISED CalledProcessError Command '['git', 'apply', '--check', 'C:\\Users\\Hzj\\AppData\\Local\\Temp\\p19138-review-patch-bmgm02ks\\bad.patch']' returned non-zero exit status 128.
```

说明：

- 在 Git worktree 内调用时被 `_outside_git_worktree()` 明确拒绝；在 Git 仓库外正常应用成功。
- 把参考补丁截断后 `git apply --check` 非零，抛出 `CalledProcessError`，不会静默跳过。
- 另做“只删掉 app.js 一个文件 diff”的部分补丁试验（保留原 LF）：

```text
TEMP= C:\Users\Hzj\AppData\Local\Temp\p19138-review-partial-t6y3j2qj
DROPPED: diff --git a/dispatch/static/dispatch/app.js b/dispatch/static/dispatch/app.js
PARTIAL_PATCH=RAISED RuntimeError patch marker missing in dispatch/static/dispatch/app.js: 'timeZone: "Asia/Shanghai"'
```

即：单文件被跳过会被候选专属标记抓住并以非零退出。

- `MARKER_CHECK=NOT_TRIGGERED` 的原因已查明：把 `alternative.patch` 冒充 `reference` 调用时，alternative 补丁本身也包含 reference 的 4 个标记（`allow_compact=True`、`data-bottom-nav`、`Cross-device layer`、`timeZone`），所以候选标签校验不会因“补丁名张冠李戴”触发。但此时补丁文件确实已完整应用（文件内容真实变化，且入口打印 `applied-patch=alternative.patch`），不是静默跳过；它不构成本轮缺陷，只是标记集重叠的观察项。候选内逐文件跳过仍由标记校验覆盖。

### 3.8 新增 UTC 用例的反向验证（临时变异体，不在仓库）

在系统临时目录复制 workspace、应用 reference 补丁后，仅删除 `app.js` 的 `timeZone: "Asia/Shanghai"` 一行，再只跑新增 UTC 用例：

```text
MUTANT_APP=C:\Users\Hzj\AppData\Local\Temp\p19138-review-mutant-qks63ctx\app
F                                                                        [100%]
=================================== FAILURES ===================================
E   AssertionError: assert '22:00–00:00' == '06:00–08:00'
...
FAILED verifier\test_03_dialog_focus.py::test_c_dialog_window_uses_asia_shanghai_in_utc_browser
1 failed in 7.36s
MUTANT_EXIT=1
```

证明该新增用例确实能抓住“UTC 浏览器弹窗显示 22:00–00:00、与列表 06:00–08:00 不一致”的旧缺陷，而不是空转断言。

### 3.9 固定种子事实（独立解析 `seed_demo.py` 的 `ROWS`）

```text
rows= 27
max_notes_chars= 95
notes_with_newline= 1
unassigned_operators= 2
BP-261229-06 lines=4 chars=95
```

与 `SOURCE_AND_LICENSE.md:14-16` 的“4 行、95 个字符、负责人为空、另一个空负责人”一致。

### 3.10 截图与 manifest

```text
manifest count=16 candidate=reference
14-phone-detail-read-failure-390x844.png phone 390x844 sha=840f4ef3d8c6
  assertions: dialog_open, read_error_message, retry_visible, loading_hidden, fields_hidden, http_status_injected
```

`check_package.py` 独立重算得到 `screenshots=16 distinct_hashes=16`。我实际打开查看了新截图 `14-phone-detail-read-failure-390x844.png`：画面可见弹窗标题“任务详情”、红色错误条“读取任务失败，请稍后重试。”和“重新读取”按钮，非加载态；`13-phone-savedata-390x844.png` 显示“已启用省流模式”且概览为 7/7/7/6，Round 1 指出的初始分布不一致已消除。

### 3.11 结束时仓库状态

```text
> git status --short
（写入本报告前无输出；写入后仅新增未跟踪的 INDEPENDENT_REVIEW.md）
> git rev-parse HEAD
eb95a5bed35a05ee53a92f5d69489b7abc94ac30
```

### 3.12 文档修复 commit 的复核（`eb95a5b..eeaac96`）

3.2–3.11 的六候选实跑发生在 `eb95a5b`；本节的 diff 证明 `eeaac96` 未改任何代码、测试、补丁或证据运行文件，因此结果可直接沿用。复核时的实际命令与输出：

```text
> git rev-parse HEAD
eeaac96b4b74dcedb680e9bc5d68d7944bc4ba50

> git branch --show-current
review-p19138

> git diff --name-only eb95a5b..eeaac96
MANIFEST.sha256
evidence/README.md

> git diff --stat eb95a5b..eeaac96
 MANIFEST.sha256    | 2 +-
 evidence/README.md | 4 ++--
 2 files changed, 3 insertions(+), 3 deletions(-)

> git diff eb95a5b..eeaac96 -- evidence/README.md
diff --git a/evidence/README.md b/evidence/README.md
index a278d82..4fc947b 100644
--- a/evidence/README.md
+++ b/evidence/README.md
@@ -5,8 +5,8 @@
 | `environment.txt` | 实跑 Python、Django、psycopg、pytest、Playwright、Pillow、PostgreSQL、Edge 与 Git 版本 |
 | `pip-freeze.txt` | 实际隔离环境依赖冻结 |
 | `runs/visible-*.txt` | 基线、参考解、替代解的 workspace 可见测试原始输出 |
-| `runs/verifier-*.txt` | 六个候选的 35 条独立验收原始输出与退出码 |
-| `screenshots/manifest.json` | 15 张截图的尺寸、caption、覆盖 AC、状态断言与 sha256 |
+| `runs/verifier-*.txt` | 六个候选的 38 条独立验收原始输出与退出码 |
+| `screenshots/manifest.json` | 16 张截图的尺寸、caption、覆盖 AC、状态断言与 sha256 |
 | `screenshots/*.png` | 真实 Headless Edge 截图（非合成拼图） |
 
 `evidence/runs/` 中每条记录包含候选名、命令、退出码与 pytest 原始输出。详情见仓库根

> .venv\Scripts\python scripts\check_manifest.py
checked=120 bad=0
MANIFEST_EXIT=0

> .venv\Scripts\python scripts\check_package.py
required_files=47 screenshots=16 distinct_hashes=16 scanned_text_files=92 banned_tokens=0
package-check=PASS
PACKAGE_EXIT=0

> git grep -n -E '35 条|15 张|35 passed|35/35' -- .
（无输出，exit 1：受跟踪文件无残留）

> git check-ignore -v .tmp
.gitignore:12:.tmp/   .tmp
```

非受跟踪的 `.tmp/` 下仍有第 1 轮旧 clone（旧文件含 35/15 字样），但 `.tmp/` 被 `.gitignore:12` 忽略，不属于当前交付树；`git status --short` 只显示未跟踪的 `INDEPENDENT_REVIEW.md`（本报告）。`scanned_text_files=92` 比初轮多 1，是因为本报告已存在于工作树并被扫描，包检查本身通过。

---

## 4. 第 1 轮 5 项缺陷逐项复核（按 `review.json` 编号）

### 4.1 [critical] 补丁应用静默跳过 → **已修复**

证据：

- `scripts/run_verifier.py:103-118` 使用 `tempfile.mkdtemp(prefix=f"harborops-verify-{candidate}-")`，副本在系统临时目录；`scripts/patch_utils.py:53-94` 先检查“不在任何 Git worktree”，再 `git apply --check`、`git apply`（均 `check=True`），随后逐文件校验 `REQUIRED_MARKERS`，并有 `FORBIDDEN_MARKERS`。
- 本次从仓库根目录执行文档入口，reference 实际输出 `applied-patch=reference.patch`、`workspace=C:\Users\Hzj\AppData\Local\Temp\harborops-verify-reference-_tf8q1vb\app`，38 passed、`verifier-exit-code=0`；alternative 同样 38 passed。
- 我的临时目录试验证明：Git worktree 内调用会被拒绝；截断补丁抛 `CalledProcessError`；只缺 app.js 的部分补丁被标记校验抓住（`patch marker missing ... timeZone`），不会静默退回 baseline。
- `collect_evidence.py:34-66`、`run_visible_tests.py:32-66`、`capture_evidence.py:150-160` 也已改用系统临时目录并共用 `apply_patch_with_assertions`。

### 4.2 [high] 详情弹窗未固定 Asia/Shanghai → **已修复**

证据：

- `solutions/overlays/reference/dispatch/static/dispatch/app.js:66-76` 与 `solutions/overlays/alternative/dispatch/static/dispatch/app.js:66-76` 的 `formatWindow` 都显式设置 `timeZone: "Asia/Shanghai"`；`grep timeZone` 在 reference/alternative 补丁及全部 overlay 的 app.js 中均命中。
- `verifier/conftest.py:52-75` 将浏览器上下文默认 `timezone_id` 设为 `Asia/Shanghai`，并允许 `timezone_id="UTC"` 覆盖；`verifier/test_03_dialog_focus.py:89-106` 在 UTC 浏览器中断言列表含 `06:00–08:00`、弹窗 `window` 字段等于 `06:00–08:00`。
- 本次 reference、alternative 的实测均 38 passed，包含该 UTC 用例；临时删除 `timeZone` 后该用例失败为 `'22:00–00:00' == '06:00–08:00'`（3.8 节），证明用例有效。

### 4.3 [medium] 读取失败 / 未分配负责人 / 多行备注 / 种子与文档一致性 → **已修复（初始遗漏的 evidence/README 过期计数已由 eeaac96 修复）**

- **详情读取 500 边界**：`verifier/test_03_dialog_focus.py:109-136` 新增用例，拦截 `**/api/orders/{order_id}/` 返回 500，断言 `[data-dialog-error]:visible` 含“读取任务失败，请稍后重试。”、“重新读取”按钮可见、loading 与字段区域隐藏、dialog 仍 `open=true`。实现侧 reference/alternative 的 `loadOrder`/`catch` 都在失败时隐藏 loading、显示错误并给出重试；本次 reference、alternative 均通过该用例。
- **未分配负责人与多行备注**：`verifier/test_03_dialog_focus.py:139-159` 新增用例，打开 `BP-261229-06`，断言卡片含“未分配”、弹窗 `operator == "未分配"`、`notes.splitlines()` 至少 4 行、含“负责人待分配”“若潮位超过警戒线”、总长 ≥80；实现侧 `formatWindow` 与 `notes` 通过 `textContent`/`pre-line` 保留换行（`reference/.../app.css:659` 为 `white-space: pre-line`）。
- **种子数据**：`workspace/dispatch/management/commands/seed_demo.py:37-47` 的 `BP-261229-06` 备注现为 4 行真实换行、95 字符；`BP-261229-06` 与 `BP-261229-17` 两个负责人为空；共 27 行。我的 AST 解析结果见 3.9 节，与 `SOURCE_AND_LICENSE.md:14-16` 一致。
- **截图**：新增 `14-phone-detail-read-failure-390x844.png`，`capture_evidence.py:519-559` 注入 500 并断言后截图，manifest 记录 `http_status_injected=500` 等断言；我实际看图确认画面为错误态（3.10 节）。
- **文档**：`EVIDENCE.md:56-61` 已写明新增断言与种子事实；根 README 的“38 条/16 张”与实测一致。

### 4.4 [medium] AC3 独立工程师复核记录缺失 → **本轮已补齐复核记录（身份限制见下）**

- 第 1 轮指出的“没有绑定 commit 的独立复核记录”，现由本文件提供：初轮绑定 `eb95a5bed35a05ee53a92f5d69489b7abc94ac30`，文档修复后最终受审 commit 为 `eeaac96b4b74dcedb680e9bc5d68d7944bc4ba50`（代码/测试/补丁与 eb95a5b 相同），含复核范围、读过哪些原文、实际命令与原始输出、发现清单、签批结论。
- **限制**：执行者是 AI 独立复核子代理，不是人类工程师，不冒充人类签名。若平台 AC3 的“工程师”只能由人类满足，则本文件不能替代人类工程师签批，需由人类工程师补签。此限制不影响本轮对代码/测试/文档的技术复核结论。
- **集成提示**：本文件截至 `eeaac96` 仍未跟踪、不在其 `MANIFEST.sha256` 中；把它提交为下一 commit 后，应同步更新 `AC_MATRIX.md:28` 的“独立复核正在本轮执行”、`EVIDENCE.md:129-131` 的“等待独立复核”表述，并重生成 `MANIFEST.sha256`。这些是记录写入后的同步动作，不是受审 commit 的代码缺陷。

### 4.5 [low] AC_MATRIX 实现位置写错 → **已修复**

证据：

- `AC_MATRIX.md:5-6` 明确写明“`workspace/` 是初始桌面基线，不是参考解”，跨端实现位于 `solutions/overlays/reference/`、`solutions/overlays/alternative/` 及 `solutions/*.patch`。
- `AC_MATRIX.md:10-17` 的 A–H 行已按补丁/overlay 定位实现，D 行正确区分 `workspace/dispatch/services.py` 的基线状态机与两补丁的视图/脚本改动。
- 独立核对：在 `workspace/dispatch/` grep `Cross-device layer|data-bottom-nav|allow_compact|fingerprint_parts|timeZone` 只命中 `services.py:108/129` 的函数参数 `allow_compact: bool = False`（既有基线能力），无 overlay 的跨端实现标记；`workspace/dispatch/templates/.../list.html` 也不含 `data-bottom-nav`。目录自述与事实一致。

---

## 5. 独立检查发现

### 5.1 新发现的可复现缺陷（初轮 FAIL 阻断项；已由 eeaac96 修复并复核关闭）

- **[low] `evidence/README.md:8-9` 的测试数与截图数过期，违反 R3 自述一致性**

  **当前状态（2026-12-29，受审 commit eeaac96）：已修复并复核通过。** 保留以下初轮发现原文作为过程记录。

  原文：

  ```text
  evidence/README.md:8: | `runs/verifier-*.txt` | 六个候选的 35 条独立验收原始输出与退出码 |
  evidence/README.md:9: | `screenshots/manifest.json` | 15 张截图的尺寸、caption、覆盖 AC、状态断言与 sha256 |
  ```

  实际事实：

  - `verifier/test_0*.py` 中 `^def test_` 计数为 4+6+7+6+4+4+4+3 = **38**；本次 reference/alternative 实跑均为 `38 passed`，baseline 为 `22 failed, 16 passed`。
  - `evidence/screenshots/manifest.json` 的 `screenshots` 数组长度为 **16**；`check_package.py` 也输出 `screenshots=16 distinct_hashes=16`。
  - 根 `README.md:46-50`、`EVIDENCE.md:30-40/95`、`AC_MATRIX.md:28/38` 已更新为 38 条 / 16 张，唯独 `evidence/README.md` 未同步，是第 2 轮修复遗漏的文档。

  影响：不影响测试正确性与候选判定；但属于 SOP R3 的“自述必须与事实一致”，且该文件在 `MANIFEST.sha256` 中。修复方式：将该两行分别改为“38 条”“16 张”，重生成 `MANIFEST.sha256`。

  文档修复复核确认（`eeaac96`）：

  - `git diff --name-only eb95a5b..eeaac96` 仅输出 `MANIFEST.sha256`、`evidence/README.md`；`git diff --stat` 为 `2 files changed, 3 insertions(+), 3 deletions(-)`。没有 `.py`/`.html`/`.css`/`.js`/`.patch`、测试或证据运行文件变化。
  - `evidence/README.md:8` 已为“六个候选的 38 条独立验收原始输出与退出码”，`:9` 已为“16 张截图…”，与实测一致。
  - 重跑 `scripts/check_manifest.py`：`checked=120 bad=0`，exit 0；`scripts/check_package.py`：`required_files=47 screenshots=16 distinct_hashes=16 scanned_text_files=92 banned_tokens=0`、`package-check=PASS`，exit 0。
  - 受跟踪文件扫描 `git grep -n -E '35 条|15 张|35 passed|35/35' -- .` 无输出（exit 1），无残留；`.tmp/` 下旧 clone 的 35/15 字样属于被 `.gitignore:12` 忽略的第 1 轮快照，不在当前交付树。

### 5.2 verifier 设计评估（非阻断）

- **未发现自证**：38 条期望值来自题面与固定种子事实（27 条、7/7/7/6、首条 06:00–08:00、13 个紧凑字段、固定排序、具体负责人/备注），不从被测实现内部函数生成 golden；并发用 8 个独立 Django Client 线程后以原始 SQL 核对；冲突由原始 SQL 直接改库制造；浏览器为真实 Headless Edge，数据库为真实 PostgreSQL。未发现 verifier 导入参考解或读取参考解输出作为期望值。
- **环境耦合**：依赖真实 PostgreSQL（`DATABASE_URL`）与本机 Microsoft Edge（`channel="msedge"`）；这是 `TASK.md:15-17` 明示的环境，且有 `HARBOROPS_BROWSER_CHANNEL`/`HARBOROPS_BROWSER_EXECUTABLE` 覆盖口。`test_03` 的 UTC 用例通过 `timezone_id` 固定浏览器时区，避免依赖宿主机时区。未发现新的静默环境依赖导致本轮结果失真。
- **覆盖评价**：A–H 均有对应测试与截图；正确实现 reference/alternative 各 38/38，baseline 22F，三类 evade 定向 19/4/1 失败，符合“不同正确实现通过、不完整/规避不通过”的证据链。
- **可选的覆盖增强（不构成本轮缺陷，不影响签批）**：`data-summary` 四个统计链接的 `href` 未被浏览器用例逐一断言；平板默认折叠与“已完成”导航项的 `aria-current` 未单独断言；冲突/读取失败只查 `[data-dialog-error]` 可见，未显式断言 `role=alert`；打开弹窗只断言焦点在 dialog 内，未断言“优先落在标题”。这些是边缘覆盖建议，不改变本轮五项缺陷的“已修复”结论。

### 5.3 文档/记录同步提示（非受审 commit 缺陷）

- 截至 `eeaac96`，`MANIFEST.sha256` 仍未包含本报告（本报告尚未跟踪）；把本报告提交为下一 commit 时需重生成 `MANIFEST.sha256` 并纳入。
- `AC_MATRIX.md:28` 的“独立复核正在本轮执行”与 `EVIDENCE.md:129-131` 的“等待独立复核”状态句仍待按本记录更新。
- 以上两项都是“复核记录落库”的收尾动作，不影响受审 commit `eeaac96` 的 PASS 结论。

### 5.4 “FAIL → 文档修复 → 复核 PASS”过程记录

| 阶段 | commit | 动作 | 结果 |
|---|---|---|---|
| 初轮独立复核 | `eb95a5bed35a05ee53a92f5d69489b7abc94ac30` | 独立复跑六候选与边界验证；逐项核对第 1 轮缺陷 | 5 项缺陷均修复；唯一新发现为 `evidence/README.md:8-9` 的 35 条/15 张过期计数（low，R3）→ **FAIL** |
| 实现方文档修复 | `eeaac96b4b74dcedb680e9bc5d68d7944bc4ba50` | 仅改 `evidence/README.md` 第 8-9 行为 38 条/16 张，重生成 `MANIFEST.sha256`，推送 `review-p19138` | 提交（相对 eb95a5b 仅 2 个文档/清单文件） |
| 文档修复复核 | `eeaac96b4b74dcedb680e9bc5d68d7944bc4ba50` | 独立检查 diff、重跑 `check_manifest.py`/`check_package.py`、受跟踪树 `git grep` 扫描 35/15 | 全部通过；代码文件未变，初轮六候选实跑结果继续有效 → **PASS** |

---

## 6. 签批

- **签批结论：PASS**（日期：2026-12-29，Asia/Shanghai；最终受审 commit `eeaac96b4b74dcedb680e9bc5d68d7944bc4ba50`）。
- **执行者身份说明：独立复核执行者：independent-reviewer 子代理（AI，非实现会话）。** 不是人类工程师签名，不冒充人类工程师；本签批仅代表该 AI 独立复核代理对 commit `eeaac96b4b74dcedb680e9bc5d68d7944bc4ba50`（代码与 `eb95a5b` 相同，仅文档/清单变化）的技术复核意见。
- **技术/功能结论**：第 1 轮 5 项缺陷均已实质修复；reference 38 passed（exit 0）、alternative 38 passed（exit 0）、baseline 22 failed/16 passed（exit 1）、evade-1 19 failed/19 passed（exit 1）、evade-2 4 failed/34 passed（exit 1）、evade-3 1 failed/37 passed（exit 1），均为我独立实跑复现。UTC 用例的反向变异验证按预期失败（22:00–00:00 vs 06:00–08:00）。上述六候选实跑发生在 `eb95a5b`；`git diff --name-only eb95a5b..eeaac96` 只有 `evidence/README.md` 与 `MANIFEST.sha256`，没有代码、测试、补丁或证据运行文件变化，因此结果对 `eeaac96` 继续有效。
- **初轮 FAIL 的唯一原因及关闭情况**：`evidence/README.md:8-9` 的过期计数（35→38，15→16）当时未随第 2 轮修复同步；`eeaac96` 已修正该两行并重生成 `MANIFEST.sha256`。本次复核 `check_manifest.py` 为 `checked=120 bad=0`、`check_package.py` 为 `package-check=PASS`，受跟踪文件无 35/15 残留，故阻断项关闭，签批由 FAIL 改为 PASS。如平台要求人类工程师签批，还需人类工程师补签。
