# 08 反向对照：去掉乐观锁条件更新的行数检查

目的：证明并发用例真的在守着「丢失更新必须被拦下」，而不是顺带跑绿。

## 步骤一：改坏

把 app/services/review.py 里 bump_version 的 rowcount 检查去掉，只保留条件更新语句：

    改前：
        result = session.execute(stmt)
        if result.rowcount != 1:
            session.refresh(draft)
            raise VersionConflictError(expected=draft.lock_version, provided=provided)
        draft.lock_version = provided + 1

    改后：
        session.execute(stmt)
        draft.lock_version = provided + 1

运行乐观锁相关用例：

    python -m pytest tests/test_api.py -k "concurrent or stale or acceptance_4" -p no:cacheprovider

末行：

    1 failed, 1 passed, 18 deselected in 5.39s

失败用例：

    FAILED tests/test_api.py::test_concurrent_writers_only_one_wins
    E  Failed: DID NOT RAISE <class "app.errors.VersionConflictError">

退出码：1

注意同一轮里 test_acceptance_4_stale_lock_version_is_409 仍然是绿的：它只构造
「请求带的版本号与库里不一致」，顺序执行时条件更新本来就命中 0 行，服务层在
读阶段就能发现不一致。真正需要 rowcount 检查的是两个写入者同时持有同一版本
的并发场景，这正是 test_concurrent_writers_only_one_wins 的存在理由。

## 步骤二：还原

把 rowcount 检查加回去后：

    python -m pytest -p no:cacheprovider

    MATRIX_CELLS=21 PASSED=21
    126 passed in 56.29s

末行：126 passed in 56.29s
退出码：0