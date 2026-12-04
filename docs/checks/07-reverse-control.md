# 07 反向对照

目的：证明测试真的在守着权限矩阵，而不是无论代码怎么写都绿。

## 步骤一：改坏

把 app/permissions.py 里普通员工的动作集合加上 ACTION_APPROVE：

    ROLE_EMPLOYEE: frozenset(
        {ACTION_CONFIRM, ACTION_SUBMIT_FOR_APPROVAL, ACTION_WITHDRAW, ACTION_APPROVE}
    ),

运行全量测试：

    python -m pytest -p no:cacheprovider

末行：

    4 failed, 101 passed in 50.60s

失败用例：

    FAILED tests/test_api.py::test_employee_cannot_approve - assert 200 == 403
    FAILED tests/test_state_machine.py::test_matrix_matches_signed_off_expectations
    FAILED tests/test_state_machine.py::test_single_cell_matches_expectation[approve-employee]
    FAILED tests/test_state_machine.py::test_employee_cannot_approve

退出码：1

## 步骤二：还原

改回原集合后运行全量测试：

    ........................................................................ [ 68%]
    .................................                                        [100%]
    MATRIX_CELLS=21 PASSED=21
    105 passed in 48.55s

末行：105 passed in 48.55s
退出码：0

## 观察到的真实缺陷与修正

第一轮改坏时，参数化矩阵测试仍然全绿（MATRIX_CELLS=21 PASSED=21），
因为它从 app/permissions.py 取期望值，改坏源等于同时改了期望，属于自洽性
检查而非正确性检查。这正是反向对照的价值：它暴露了单靠参数化矩阵测试守不住
权限声明。

因此补充了 tests/test_state_machine.py 里的 EXPECTED_MATRIX：21 格逐格手写的
绝对期望值，与 permissions.matrix() 整体比对，另有 21 个单格断言。补上之后
同样的改坏会让 4 个用例变红，还原即恢复全绿。

结论：矩阵测试（自洽）与绝对期望表（正确性）必须并存，缺一不可。
