# HarborOps 独立验收套件

本套件不读取参考解生成的期望值。固定事实（27 条任务、状态分布、顺序、负责人空值、备注、
状态机）硬编码在测试中；浏览器断言只读取实际 DOM 与真实请求；并发测试通过独立 SQL 检查
PostgreSQL 行锁结果；ETag 测试从真实响应头取值并检查失效。

| 文件 | 覆盖 |
|---|---|
| `test_01_layout.py` | 桌面/平板/手机布局、无横向溢出、底部导航、中文化枚举 |
| `test_02_filter_navigation.py` | 筛选披露、自动展开、空态、筛选保留、分页 |
| `test_03_dialog_focus.py` | 原生弹窗、全屏/侧栏形态、焦点进入/循环/Escape/返回、UTC 浏览器下的 `Asia/Shanghai` 时间、详情读取 500 错误、未分配负责人与真实换行备注 |
| `test_04_transition_contract.py` | 状态机、CSRF、并发行锁、成功同步、409 冲突与重新读取 |
| `test_05_media_savedata.py` | 六张图片、`picture` 三宽双格式、Save-Data 与 Vary |
| `test_06_compact_api.py` | 13 字段紧凑接口、ETag/304、缓存头、查询预算 |
| `test_07_regression.py` | 既有计数、组合筛选、排序、分页、详情、healthz、无脚本降级 |
| `test_08_accessibility.py` | 44px 触控、可见焦点、表单/导航可访问名称 |

从仓库根目录运行统一入口：

```text
.venv\Scripts\python scripts/run_verifier.py --candidate baseline
```

可用候选为 `baseline`、`reference`、`alternative`、`evade-1`、`evade-2`、`evade-3`。
需要真实 PostgreSQL；`DATABASE_URL` 可从环境变量或未入库的 `.env.local` 提供。浏览器默认
调用本机 Edge，可用 `HARBOROPS_BROWSER_CHANNEL` 或 `HARBOROPS_BROWSER_EXECUTABLE` 覆盖。

统一入口把临时副本放在系统临时目录（Git 工作树之外），应用补丁后再检查候选专属文件标记；
若补丁被跳过或只生效一部分，立即以非零退出，不会静默退回 baseline。
