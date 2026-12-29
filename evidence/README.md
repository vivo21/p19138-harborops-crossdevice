# 证据目录

| 路径 | 内容 |
|---|---|
| `environment.txt` | 实跑 Python、Django、psycopg、pytest、Playwright、Pillow、PostgreSQL、Edge 与 Git 版本 |
| `pip-freeze.txt` | 实际隔离环境依赖冻结 |
| `runs/visible-*.txt` | 基线、参考解、替代解的 workspace 可见测试原始输出 |
| `runs/verifier-*.txt` | 六个候选的 35 条独立验收原始输出与退出码 |
| `screenshots/manifest.json` | 15 张截图的尺寸、caption、覆盖 AC、状态断言与 sha256 |
| `screenshots/*.png` | 真实 Headless Edge 截图（非合成拼图） |

`evidence/runs/` 中每条记录包含候选名、命令、退出码与 pytest 原始输出。详情见仓库根
`EVIDENCE.md` 与 `AC_MATRIX.md`。
