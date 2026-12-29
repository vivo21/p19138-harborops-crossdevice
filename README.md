【19138 B5 跨端适配·Django + Postgres·专家】delivering / 2026-12-29

# HarborOps 港区驳运调度台 · 跨端适配基准题包

本目录是 ClawHunt 问题 19138 的原创基准题包。题包让做题者改造一个既有 Django + PostgreSQL
调度台，使同一套业务流程在桌面、平板与手机上都有完整、可访问且可验证的体验，同时保持
既有 API 契约、数据一致性和查询预算。

## 目录

| 路径 | 用途 |
|---|---|
| `TASK.md` | 交给做题者的完整题面与验收标准 |
| `workspace/` | 初始 workspace：可运行的桌面基线、真实 PG schema、虚构业务数据与可见测试 |
| `verifier/` | 独立验收套件：Django/Postgres 契约与回归、Playwright 三断点交互 |
| `solutions/` | 参考解、替代参考解与规避/不完整解补丁 |
| `evidence/` | 实际运行输出、截图、manifest、反向验证记录 |
| `scripts/` | 环境启动、素材生成、证据与发布前门禁脚本 |
| `AC_MATRIX.md` | 题面 A–H 与平台 AC1–5 到实现、测试、截图的逐条映射 |
| `EVIDENCE.md` | 运行环境、原始结果摘要、反向验证与复现步骤 |
| `INDEPENDENT_REVIEW.md` | 独立复核代理的签批记录（受审 commit、范围、命令、原始输出、问题清单与身份限制） |
| `MANIFEST.sha256` | 交付文件 SHA-256 总表 |
| `SOURCE_AND_LICENSE.md` | 素材来源、授权范围与第三方组件许可 |

## 快速验证

在仓库根目录创建隔离环境并安装依赖：

```text
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

设置 `DATABASE_URL` 指向一个可创建测试库的 PostgreSQL 用户（本地开发也可写在不入库的
`.env.local`），然后运行统一入口：

```text
.venv\Scripts\python scripts/run_verifier.py --candidate reference
```

`--candidate` 可取 `baseline`、`reference`、`alternative`、`evade-1`、`evade-2`、`evade-3`。
统一入口会把临时副本放到系统临时目录（Git 工作树之外），应用补丁后校验候选专属文件标记，
再使用真实 PostgreSQL 和真实 Headless Edge 跑完整验收；不会修改当前 checkout。

## 本次实跑摘要

- 独立验收固定为 38 条；`reference` 与 `alternative` 各 38/38 通过。
- 初始 `baseline` 22 失败 / 16 通过；三类规避解分别 19 / 4 / 1 条失败。
- 可见 workspace 测试 10 条；基线、参考解、替代解均通过。
- 16 张真实 viewport 截图（1440×900、1024×768、390×844）全部 sha256 互异，见
  `evidence/screenshots/manifest.json`。
- 环境与原始输出见 `evidence/environment.txt` 与 `evidence/runs/`。

`scripts/capture_evidence.py` 会重置 `DATABASE_URL` 所指数据库中的题包数据并重启真实服务，
只应指向本题包的开发/证据库；仓库与脚本不包含任何 ClawHunt API 凭证。

## 状态

第 1 轮独立审查发现的补丁应用、时区、边界验收与文档位置缺陷已修复并全量重跑；第 2 轮技术
复核确认两套实现各 38/38、截图与门禁通过。**当前仍被 AC3 的“工程师独立设计复核”阻塞**：
现有 `INDEPENDENT_REVIEW.md` 是 AI 独立复核子代理的签批，不是人类/具备资质的独立工程师签批，
且未取得客户/平台书面豁免；不能替代人工签批。公开仓库证据中的本机用户名/临时路径已脱敏为
`%TEMP%`。本仓冻结期间只推公开审查分支，不推 `main`，不提交平台 solution。
公开仓库地址：`vivo21/p19138-harborops-crossdevice`。
