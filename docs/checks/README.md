# 证据清单

每条证据都记录：命令、退出码、真实末行。数据库连接串在下面统一记为
postgresql+psycopg://<user>:<secret>@<db-host>:<port>/clawhunt2160_test，
实际取值来自本机环境变量，不写进仓库。

| 编号 | 文件 | 验证内容 | 末行 | 退出码 |
| --- | --- | --- | --- | --- |
| 01 | 01-config-guard.md | 八个必填变量缺失/非法即失败、无默认值 | CONFIG_CASES=5 UNEXPECTED=0 | 0 |
| 02 | 02-migration.md | Alembic 迁移四步 | 0001_initial (head) | 0 |
| 03 | 03-pytest-full.md | 全量测试（133 条） | 133 passed in 24.24s | 0 |
| 04 | 04-matrix-cells.md | 权限矩阵格数（4 行 x 7 动作） | ALLOWED=16 DENIED=5 NOT_FOUND=7 | 0 |
| 05 | 05-openapi.md | OpenAPI 导出 | OPENAPI_WRITTEN=openapi.json | 0 |
| 06 | 06-ascii-path.md | ASCII 路径复跑 | 133 passed in 15.98s | 0 |
| 07 | 07-reverse-control.md | 反向对照：改坏权限矩阵 | 133 passed in 23.33s（还原后） | 0 |
| 08 | 08-lock-reverse-control.md | 反向对照：去掉乐观锁行数检查 | 133 passed in 16.78s（还原后） | 0 |
| 09 | 09-identity-reverse-control.md | 反向对照：把验签改成恒真 | 133 passed in 24.26s（还原后） | 0 |
| 10 | 10-offline-subset.log | 离线子集：不连库、不读环境变量 | 76 passed, 57 deselected in 0.53s | 0 |
| 11 | 11-offline-check.log | 离线自检脚本四条契约 | OFFLINE CHECK: PASS | 0 |

三条反向对照的「改坏」分支退出码均为 1，变红用例数分别是 4 / 1 / 7。
矩阵格数 28 = 4 行（普通员工 / 主管 / 网关管理员 / 其他 site 的员工）x 7 动作；
其他 site 员工一行 7 格全部期望 404。