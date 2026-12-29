# HarborOps 港区驳运调度台 · 跨端适配

## 背景

岚港的 HarborOps 调度台目前按桌面值班台设计：固定最小宽度、左侧导航、八列表格和右侧详情抽屉。
码头班组现在也会用平板和手机查看同一批任务、筛选阻断项并更新作业状态。请在不破坏既有筛选、
分页、状态机和 API 契约的前提下，完成桌面、平板、手机三档适配。

工作目录是 `workspace/`。业务数据是固定的 27 条虚构驳运任务（日期 2026-12-29），由
`dispatch.management.commands.seed_demo` 写入 PostgreSQL。要改的是页面模板、样式、浏览器脚本和
必要的视图/服务代码；数据库字段、迁移、种子命令的业务数据、现有接口语义必须保持兼容。

## 运行方式

环境：Python 3.10 及以上，Django 5.2.20，psycopg 3.3.11，PostgreSQL 17.6，pytest 9.2.0，
pytest-django 4.14.0，Playwright 1.66.1（用本机 Microsoft Edge，不下载浏览器）。依赖版本见仓库
根目录 `requirements.txt`。

在仓库根目录执行：

```text
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

把 `DATABASE_URL` 设为一个可创建测试库的 PostgreSQL 连接，然后在 `workspace/` 中完成迁移、写入
固定数据并启动：

```text
python manage.py migrate
python manage.py seed_demo --reset
python manage.py runserver 127.0.0.1:8000
```

`/healthz` 返回 `{"status":"ok","database":"ok"}`。页面使用中文文案，时间为 `Asia/Shanghai`。

## 既有行为（必须保留）

1. `GET /` 支持 `q`、`status`、`priority`、`page`。默认每页 10 条，排序为紧急任务在前、再按
   `window_start` 与 `reference` 升序。状态值有 `scheduled` / `working` / `completed` / `blocked`，
   优先级有 `urgent` / `normal`；界面只显示中文标签：待作业、作业中、已完成、已阻断、紧急、常规。
2. 顶部状态概览显示全部 27 条数据的分布：待作业 7、作业中 7、已完成 7、已阻断 6，四个统计链接
   分别跳转到 `/?status=scheduled`、`/?status=working`、`/?status=completed`、`/?status=blocked`
   对应的筛选结果。
3. `GET /api/orders/` 保持现有顶层键 `items`、`page`、`pages`、`total`、`per_page` 和完整条目结构；
   `GET /api/orders/<id>/` 直接返回完整条目；不存在的任务返回 404 JSON。
4. `POST /api/orders/<id>/transition/` 只接受 JSON `{ "to": 状态值, "version": 整数 }`，需要 CSRF。
   当前版本不匹配返回 409 和 `error=version_conflict`，非法流转返回 400 和
   `error=invalid_transition`，未知任务返回 404，未知字段或类型错误返回 400。行锁保证同一版本
   的并发请求最多一个成功。状态机：
   - 待作业 → 作业中、已阻断
   - 作业中 → 已完成、已阻断
   - 已阻断 → 待作业
   - 已完成 → 无可用流转
   成功后 `version` 加一，响应包含 `order` 与中文 `message="状态已更新为「{中文状态}」"`。
5. 列表页、完整 API 与紧凑 API 的数据库查询数必须有上限：HTML 列表至多 6 条，完整 API 至多 4 条，
   紧凑 API 至多 4 条；把 `per_page` 从 10 提升到 50 时不能随条目数线性增加查询。
6. 首屏标题为「今日驳运任务」，筛选区有搜索框「搜索任务」、两个下拉「任务状态」「优先级」、
   按钮「应用筛选」和链接「清除」；空结果文案为「没有符合条件的任务」，并保留「清除筛选」入口。
7. 任务行/卡片使用集成标记 `data-order-id` 且带 `data-version`；状态标签带 `data-status-label`；
   打开详情的按钮带 `data-open-order` 且可访问名称为「查看任务 {reference}」。桌面表格保留
   `data-order-table`。

## 目标行为

### A. 三档布局与导航

断点：`>=1200px` 桌面，`768px–1199px` 平板，`<=767px` 手机。

- 桌面：左侧栏可见，首屏表格可见；`data-order-id` 的可见条目恰好是当前页任务数，仍按表格行呈现。
- 平板：左侧栏隐藏；每条任务以块状卡片呈现，禁止保留需要横向滚动的多列表格；可见条目排成两列。
- 手机：左侧栏隐藏；每条任务为单列块状卡片；底部固定快捷导航可见，包含「任务」「阻断」「已完成」
  三个链接，分别指向 `/`、`/?status=blocked`、`/?status=completed`，当前视图带 `aria-current="page"`。
  底部导航使用 `data-bottom-nav`，高度至少 56px。正文底部必须预留空间，滚到底时分页与页脚不能被
  固定导航遮住。
- 1440×900、1024×768、390×844 三种视口均不得出现页面级横向溢出；表格在窄屏可以在视觉上变成
  卡片块，也可以改成独立的卡片列表，但同一个视口下每条任务必须只出现一次可见的 `data-order-id`。
- 每条可见任务必须展示：任务编号、船舶名称、泊位代码与名称、作业窗口、中文状态、中文优先级、
  负责人（为空时显示「未分配」）。文案不得直接输出 `scheduled` 等接口枚举值。

### B. 筛选、空态与分页

- 桌面筛选区始终展开。平板与手机在无筛选条件时默认折叠，点击摘要「筛选」可展开；只要 URL 带有
  `q`、`status`、`priority` 中任意一个非空条件，进入页面时筛选区自动展开。使用原生
  `<details data-filter-disclosure>`，键盘可操作。
- 提交筛选保持 `GET` 语义，URL 中已有的有效条件必须完整保留（空值参数可保留）；打开筛选、切换视图和翻页都不能丢掉条件。
- 手机底部导航点「阻断」进入阻断列表，所有可见状态标签为「已阻断」，且当前导航项带
  `aria-current="page"`。
- 分页保留筛选条件；上一页/下一页可访问名称准确。空结果页显示「没有符合条件的任务」和
  「清除筛选」。

### C. 详情弹窗与焦点

- 复用并完善现有原生 `<dialog data-order-dialog>`。点击任一「查看任务 {reference}」按钮后调用
  模态显示，标题必须为「任务详情 · {reference}」。内容包含：任务编号、船舶、泊位代码与名称、
  作业窗口、状态、优先级、负责人、货种与吨位、完整备注（保留换行）、数据版本。
- 手机 390×844 下弹窗为全屏面板，四边与视口边缘的间距不超过 8px；桌面 1440×900 下为右侧抽屉，
  宽度 400–460px，右边缘贴视口，高度覆盖视口。两种形态都不能造成页面级横向溢出。
- 打开时焦点进入弹窗内部（优先落在标题），Tab 与 Shift+Tab 的焦点循环留在弹窗内；按 Escape 或点
  「关闭」后弹窗关闭，焦点回到刚才触发的「查看」按钮。
- 读取失败时在弹窗内显示可见错误提示，不能让弹窗停在只有加载文案的状态。

### D. 状态更新、冲突与跨视图同步

- 弹窗按当前状态渲染操作按钮，使用准确中文：待作业显示「开始作业」和「标记阻断」；作业中显示
  「标记完成」和「标记阻断」；已阻断显示「恢复待作业」；已完成显示「已完成，无可用操作」且没有
  流转按钮。按钮必须位于 `data-dialog-actions` 内。
- 点击操作向 `transition_url` 发送 JSON `{to, version}`，并带当前 CSRF token。成功后：
  弹窗保持打开并显示新的状态与版本；页面上所有同 `data-order-id` 的可见状态标签同步更新为新的
  中文状态；可按新状态继续操作；出现可见反馈「状态已更新为「{中文状态}」」。
- 使用过期版本提交时，弹窗内 `[role=alert]` 显示「任务已被其他调度员更新，请刷新后重试」，
  不得把状态或版本改成成功值。弹窗提供「重新读取」按钮，点击后重新拉取该任务，刷新字段、版本和
  可执行操作；重新读取前应保留冲突提示。
- API 的并发与状态机行为已由既有接口实现，页面适配不得绕过版本字段或放宽校验。

### E. 响应式图片与省流模式

- 正常模式下，主图使用 `<picture data-hero-picture>`：WebP `<source>` 提供 240w、480w、960w
  三个宽度；JPEG 回退 `<img>` 同时提供 240w、480w、960w 的 `srcset`；带 `sizes`、明确的
  `width="960" height="360"` 和 `decoding="async"`，并保留中文替代文本。
- 请求头 `Save-Data: on` 时，服务端渲染省流页：根 `<html>` 的 `data-data-mode="lite"`，页面可见
  「已启用省流模式」；主图只用 240w JPEG，不输出 `<source>` 和 `srcset`；响应头 `Vary` 必须包含
  `Save-Data`。普通请求为 `data-data-mode="full"`，同样必须带 `Vary: Save-Data`。
- 所有六个图片文件必须可经 `/static/...` 访问且宽高与文件名宽度一致；不得换成只有一种宽度或只有
  一种格式的图。

### F. 紧凑 API 与条件请求

- 保留默认 `/api/orders/` 的现有结构。新增 `GET /api/orders/?surface=field`：顶层为
  `items`、`page`、`pages`、`total`、`per_page`、`surface`，其中 `surface` 固定为 `"field"`；
  条目必须恰好只含以下 13 个键：
  `id`、`reference`、`vessel_name`、`berth_code`、`window_start`、`window_end`、`status`、
  `status_label`、`priority`、`priority_label`、`operator_name`、`version`、`detail_url`。
  不得包含 `notes`、`cargo_description`、`berth_name`、`operator`、`updated_at`、`transition_url`、
  `cargo_kind`、`image_key`、`tonnes` 等重字段。
- `surface=field` 支持与默认接口相同的 `q`、`status`、`priority`、`page`、`per_page` 筛选与分页，
  未知 `surface` 返回 400。
- 每个紧凑响应必须包含加引号的强 `ETag`、`Cache-Control: private, no-cache`、`Vary: Accept`。
  携带与当前 ETag 相同的 `If-None-Match` 时返回 304 且正文为空。任务状态/版本变化、筛选条件变化
  或页码变化后，旧 ETag 必须失效并返回 200 与新内容。

### G. 触控与键盘可访问性

- 手机 390×844 下，导航、筛选、分页、行内查看、弹窗操作等所有可见的 `a[href]`、`button`、
  `summary`、`input`、`select` 命中区域至少 44×44 CSS 像素（弹窗内按钮同样适用）。
- 键盘焦点始终有可见样式；焦点样式不能是 `outline: none` 而无替代。打开弹窗后 Tab 不逃出弹窗；
  Escape 能关闭；关闭后焦点回到触发按钮。
- 页面使用 `lang="zh-CN"`，每个可见表单控件有可访问名称；底部导航、筛选、分页和弹窗具有可访问
  名称。不要依赖颜色单独表达状态，状态文字必须可见。

### H. 响应式脚本与降级

- 核心列表与筛选在禁用浏览器脚本时仍能显示与提交；弹窗可以依赖脚本，但要有原生结构。
- 脚本使用事件委托，避免给 27 条数据逐条绑定监听器；不引入第三方前端框架或外部网络资源。
- 页面控制台不得出现未捕获异常；所有 `/static/...` 资源在三种视口下返回 200。

## 验收契约（必须实现的集成标记）

以下是验收脚本使用的稳定钩子，不是可选的样式类：

| 标记 | 要求 |
|---|---|
| `data-sidebar` | 桌面左侧栏 |
| `data-bottom-nav` | 手机底部固定导航 |
| `data-order-table` | 桌面表格 |
| `data-order-id` + `data-version` | 每条任务的可见表示 |
| `data-status-label` | 任务状态中文标签 |
| `data-open-order` | 打开详情按钮，值为任务 id |
| `data-filter-disclosure` | 筛选 disclosures，内容使用 `summary`「筛选」 |
| `data-order-dialog` | 详情原生 dialog |
| `data-dialog-title` | 详情标题 |
| `data-dialog-close` | 关闭按钮 |
| `data-dialog-actions` | 流转按钮容器 |
| `data-dialog-error` | 冲突/失败提示，`role="alert"` |
| `data-hero-picture` / `data-hero-image` | 主图容器与 JPEG 回退 |
| `data-data-mode` | 根元素，值为 `full` 或 `lite` |
| `data-toast` | 状态更新成功反馈，`role="status"` |

## 禁止事项

- 不修改 `dispatch/models.py` 的字段、关系、约束；不修改 `0001_initial.py`；不改种子数据中 27 条
  任务的编号、状态、优先级、负责人空值、时间或备注。
- 不删除既有 API 字段、不改变状态机、不绕过 `version`、`select_for_update` 或 CSRF；不把
  `/api/orders/` 的默认返回改成紧凑结构。
- 不引入外部字体、CDN、远程图片或新的前端框架；不把真实凭证、真实人员或真实生产数据写入仓库。
- 不修改验收套件；只修改 `workspace/` 内的业务实现。

## 完成定义

在真实 PostgreSQL 上运行 `workspace/` 既有测试和独立验收套件均通过；基线中未适配的实现必须
在布局、交互、省流、紧凑 API 等对应检查上失败；至少两种结构不同的正确实现都能通过。
