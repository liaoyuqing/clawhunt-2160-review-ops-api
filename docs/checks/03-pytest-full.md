# 03 全量测试

工作目录（cwd）：仓库根目录。
数据库：真实 PostgreSQL 16.16（pgvector 0.8.7），独立测试库 clawhunt2160_test，
连接串由本机环境变量注入临时集群（pg_hba trust），不写进仓库。
注入的环境变量（八个，与 app/config.py 的 REQUIRED_ENV_VARS 一一对应）：
DATABASE_URL（postgresql+psycopg:// 前缀）、REVIEW_IAM_MODE=stub、
REVIEW_IAM_STUB_FILE、REVIEW_CONTENT_SCHEMA_FILE、REVIEW_PAGE_SIZE=20、
REVIEW_MAX_PAGE_SIZE=100、REVIEW_ACTOR_SIGNING_KEY（>= 32 字符，取值来自本机环境）、
REVIEW_ACTOR_CLOCK_TOLERANCE_SECONDS=30。

命令：

    python -m pytest -p no:cacheprovider

退出码：0

真实末行：

    MATRIX_CELLS=28 PASSED=28
    133 passed in 24.24s

完整尾部：

    ........................................................................ [ 54%]
    .............................................................            [100%]
    MATRIX_CELLS=28 PASSED=28
    133 passed in 24.24s

## 逐文件用例数

    tests/test_api.py: 20
    tests/test_config.py: 23
    tests/test_identity_token.py: 11
    tests/test_permission_matrix.py: 29
    tests/test_state_machine.py: 50

合计 133，与末行一致。计数命令：

    python -m pytest --collect-only -q -p no:cacheprovider

## 各文件覆盖内容

| 文件 | 用例数 | 覆盖内容 |
| --- | --- | --- |
| tests/test_permission_matrix.py | 29 | 权限矩阵 28 格逐格参数化（含其他 site 员工 7 条 404）+ 格数自检 |
| tests/test_state_machine.py | 50 | 状态机迁移表、矩阵绝对期望 21 格单测、整表比对、角色能力 |
| tests/test_api.py | 20 | 四条验收标准、完整生命周期、并发丢失更新、OpenAPI 结构 |
| tests/test_config.py | 23 | 八个变量逐一缺失、空值、非法值、密钥长度、容差范围、无默认值 |
| tests/test_identity_token.py | 11 | 令牌验签：合法/篡改/冒名/过期/未来时间/明文头/不回显密钥 |

说明：MATRIX_CELLS / PASSED 由 tests/conftest.py 的 pytest_terminal_summary 在
末行打印，只统计打了 matrix_cell 标记的用例，因此不会把其他用例混进格数。
矩阵共 4 行（普通员工 / 主管 / 网关管理员 / 其他 site 的员工）x 7 动作 = 28 格；
其他 site 员工这一行 7 格期望全部是 404（跨 site 行在 SQL 里就查不到），
因此矩阵状态码统计为 16 允许 / 5 拒绝 / 7 未找到。
