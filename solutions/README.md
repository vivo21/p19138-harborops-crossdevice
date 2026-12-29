# 参考解、替代解与不完整解

所有补丁都以 `workspace/` 为根生成；统一入口把副本放到 Git 工作树之外再 `git apply`，并校验
候选专属文件标记，防止静默跳过。补丁由 `scripts/build_patches.py` 从 `solutions/overlays/` 生成，便于审计。

| 候选 | 补丁 | 设计 | 预期结果 |
|---|---|---|---|
| `baseline` | 无 | 初始桌面基线：固定 1180px、表格、桌面详情抽屉 | 38 条独立验收中应失败 22 条；10 条可见基线测试通过 |
| `reference` | `reference.patch` | 独立移动卡片列表 + CSS 媒体查询 + 在线拉取详情 + 哈希 ETag | 38/38 通过 |
| `alternative` | `alternative.patch` | 把同一张语义表格用 CSS 重排成卡片 + 在线拉取详情 + 元数据 ETag | 38/38 通过 |
| `evade-1` | `evade-1.patch` | 只做后端与交互，不加载跨端样式，保留 1180px 最小宽度与双份可见任务 | 布局、导航、弹窗与触控失败 |
| `evade-2` | `evade-2.patch` | 响应式界面正确，但主图退化为单张 480w JPEG，省流响应与 Vary 被删除 | 4 条图片/省流检查失败 |
| `evade-3` | `evade-3.patch` | 响应式与省流正确，但 409 后自动用最新版本重试，破坏冲突提示与“重新读取”语义 | 冲突交互检查失败 |

参考解与替代解在同样 38 条独立验收下通过，证明验收不绑定单一 DOM 结构或单一数据展示实现。
三份规避解分别破坏布局、图片/省流、乐观锁冲突交互，证明检查不是只读自述。

## 复跑

在仓库根目录：

```text
.venv\Scripts\python scripts\run_verifier.py --candidate reference
```

也可把候选名换成 `baseline`、`alternative`、`evade-1`、`evade-2`、`evade-3`。脚本只操作临时副本。
