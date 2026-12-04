# 03 全量测试

命令（仓库根目录，6 个环境变量已注入）：

    python -m pytest -p no:cacheprovider

输出（末尾 8 行）：

    ........................................................................ [ 68%]
    .................................                                        [100%]
    MATRIX_CELLS=21 PASSED=21
    105 passed in 48.55s

末行：105 passed in 48.55s
退出码：0

说明：105 个用例含权限矩阵 21 格、状态机迁移、五个验收标准、配置守卫与
OpenAPI 结构。MATRIX_CELLS / PASSED 由 tests/conftest.py 的
pytest_terminal_summary 在末行打印，用于核对格数。
