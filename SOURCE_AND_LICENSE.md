# 来源与授权说明

## 来源

本仓库是 ClawHunt 问题 19138 的原创基准题包，由执行 Agent 于 2026-12-29 为本次交付编写。

| 组成 | 来源 | 说明 |
|---|---|---|
| Django 项目、模板、样式、脚本、验收套件、参考解与规避解 | 原创编写 | 未复制其他题包、客户项目或第三方业务代码 |
| 27 条驳运任务、6 个泊位、5 个调度员 | `workspace/dispatch/management/commands/seed_demo.py` | 全部为虚构实体与确定性数据；无真实人员、企业、船名或生产记录 |
| `berth-hero-*.jpg` / `.webp` | `scripts/generate_assets.py` | 纯程序绘制的抽象港区插画，种子 19138，不含第三方图片或字体 |
| 任务文本、说明与证据 | 本仓库 | 不含有效凭证、API key、手机号、邮箱或真实客户名称 |

固定数据日期为 2026-12-29（Asia/Shanghai），状态分布为待作业 7、作业中 7、已完成 7、已阻断 6。
备注包含空字符串与较长中文文本；`BP-261229-06` 的备注为 4 行真实换行、95 个字符且负责人为空，
`BP-261229-17` 负责人也为空，用于覆盖空值、多行、长文本和边界显示。

## 授权

1. **代码**：`workspace/`、`verifier/`、`scripts/`、`solutions/` 中的原创代码以 MIT License 授权，
   全文见 `LICENSE`。
2. **题面、数据与图片**：`TASK.md`、固定虚构数据集、生成的 JPG/WebP 图片与文档以
   Creative Commons Attribution 4.0 International（CC BY 4.0）授权。授权范围明确包括复制、
   分发、修改、商业使用、模型训练、微调、评测、合成数据生成与再分发；衍生作品保留署名
   “HarborOps benchmark, problem 19138”即可。
3. **交付给 ClawHunt 客户的范围**：上述授权永久、全球、免费、不可撤销，覆盖 AI 模型训练与评测，
   允许改写加工和再授权给最终用户。客户可将其与自有题目混合、裁剪或改写，无需另行取得书面许可。
4. 本仓库不包含任何真实生产数据、有效凭证或个人隐私；所有依赖由使用者按各自许可证单独安装，
   未在本仓库中再分发其源码或二进制。

## 第三方运行依赖（未随仓库再分发）

版本为本机实际安装并通过测试的值；许可证按其官方发布信息列示。

| 依赖 | 版本 | 许可证 | 用途 |
|---|---|---|---|
| Django | 5.2.20 | BSD-3-Clause | Web 框架 |
| psycopg / psycopg-binary | 3.3.11 | LGPL-3.0-only | PostgreSQL 驱动 |
| pytest | 9.2.0 | MIT | 测试运行器 |
| pytest-django | 4.14.0 | BSD-3-Clause | Django 测试集成 |
| Playwright（Python） | 1.66.1 | Apache-2.0 | 驱动本机 Edge 做真实浏览器验收 |
| Pillow | 12.3.0 | MIT-CMU（HPND） | 生成与检查原创图片 |
| PostgreSQL | 17.6 | PostgreSQL License | 数据库服务 |
| Microsoft Edge | 本机 159.0.4402.78 | Microsoft 专有许可 | 系统浏览器，不随仓库分发 |

仓库内的 `requirements.txt` 只声明依赖，不包含这些项目的源代码、安装包或凭证。
