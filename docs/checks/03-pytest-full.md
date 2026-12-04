# 03 全量测试

工作目录（cwd）：仓库根目录。
数据库：真实 PostgreSQL 16.16（pgvector 0.8.7），独立测试库 clawhunt2160_test。
注入的环境变量：DATABASE_URL（postgresql+psycopg:// 前缀）、REVIEW_IAM_MODE=stub、
REVIEW_IAM_STUB_FILE、REVIEW_CONTENT_SCHEMA_FILE、REVIEW_PAGE_SIZE=20、
REVIEW_MAX_PAGE_SIZE=100。

命令：

    python -m pytest -p no:cacheprovider

退出码：0

真实末行：

    MATRIX_CELLS=21 PASSED=21
    106 passed in 53.25s

完整尾部：

    ........................................................................ [ 67%]
    ..................................                                       [100%]
    MATRIX_CELLS=21 PASSED=21
    106 passed in 53.25s

## 逐文件用例数

    tests/test_api.py: 20
    tests/test_config.py: 14
    tests/test_permission_matrix.py: 22
    tests/test_state_machine.py: 50

合计 106，与末行一致。计数命令：

    python -m pytest --collect-only -q -p no:cacheprovider

## 各文件覆盖内容

| 文件 | 用例数 | 覆盖内容 |
| --- | --- | --- |
| tests/test_permission_matrix.py | 22 | 权限矩阵 21 格逐格参数化 + 格数自检 |
| tests/test_state_machine.py | 50 | 状态机迁移表、矩阵绝对期望 21 格单测、整表比对、角色能力 |
| tests/test_api.py | 20 | 五条验收标准、完整生命周期、并发丢失更新、OpenAPI 结构 |
| tests/test_config.py | 14 | 六个变量逐一缺失、空值、非法值、无默认值 |

说明：MATRIX_CELLS / PASSED 由 tests/conftest.py 的 pytest_terminal_summary 在
末行打印，只统计打了 matrix_cell 标记的用例，因此不会把其他用例混进格数。
