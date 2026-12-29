# HarborOps 初始 workspace

这是 19138 题包的桌面基线。业务说明、运行方式、既有契约与验收标准见仓库根目录 `TASK.md`。

快速启动：

```text
python manage.py migrate
python manage.py seed_demo --reset
python manage.py runserver 127.0.0.1:8000
```

运行可见测试：

```text
python -m pytest -q
```

数据库通过环境变量 `DATABASE_URL` 提供，例如
`postgresql://user:password@127.0.0.1:5432/harborops`。仓库根目录的 `.env.local`（不入库）会被
本地开发环境自动读取。基线数据、接口与状态机测试全部通过；跨端行为由题包独立验收套件检查。
