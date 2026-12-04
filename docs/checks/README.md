# 证据清单

每条证据都记录：命令、退出码、真实末行。数据库连接串在下面统一记为
postgresql+psycopg://<user>:<secret>@<db-host>:<port>/clawhunt2160_test，
实际取值来自本机环境变量，不写进仓库。

| 编号 | 文件 | 验证内容 | 末行 | 退出码 |
| --- | --- | --- | --- | --- |
| 01 | 01-config-guard.md | 配置缺失即失败、无默认值 | CONFIG_CASES=3 UNEXPECTED=0 | 0 |
| 02 | 02-migration.md | Alembic 迁移到 head | 0001_initial (head) | 0 |
| 03 | 03-pytest-full.md | 全量测试 | 106 passed in 49.45s | 0 |
| 04 | 04-matrix-cells.md | 权限矩阵格数 | ALLOWED=16 DENIED=5 | 0 |
| 05 | 05-openapi.md | OpenAPI 导出 | OPENAPI_WRITTEN=openapi.json | 0 |
| 06 | 06-ascii-path.md | ASCII 路径复跑 | 106 passed in 47.34s | 0 |
| 07 | 07-reverse-control.md | 反向对照：改坏权限矩阵 | 106 passed in 49.45s | 0 |
| 08 | 08-lock-reverse-control.md | 反向对照：去掉乐观锁条件更新 | 106 passed in 49.45s | 0 |
