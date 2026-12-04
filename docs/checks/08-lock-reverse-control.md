# 08 反向对照：乐观锁的条件更新

目的：证明「过期 lock_version 返回 409」不只是靠读后比较巧合成立，而是写库处
真的挡住了并发丢失更新。

## 为什么需要这一步

服务层原本是「读出来比较 lock_version，一致就 +1 写回」。单请求顺序执行时它是对的，
两个请求同时读到同一版本时两个都能通过比较，后者会把前者覆盖掉，这就是丢失更新。
因此写库改成了条件更新：

    UPDATE review_draft
       SET lock_version = lock_version_expected + 1, status = ...
     WHERE id = :id AND lock_version = :expected

只有命中一行才算成功，rowcount 为 0 一律 409 VERSION_CONFLICT。

## 步骤一：去掉条件更新的守卫

把 bump_version 里 rowcount 检查改成放过：

    result = session.execute(stmt)
    if result.rowcount != 1:
        pass

运行并发与锁相关用例：

    python -m pytest tests/test_api.py -k "concurrent or stale or acceptance_4"

输出：

    >           with _pytest.raises(VersionConflictError):
    E           Failed: DID NOT RAISE <class 'app.errors.VersionConflictError'>
    FAILED tests/test_api.py::test_concurrent_writers_only_one_wins - Failed: DID...
    1 failed, 1 passed, 18 deselected in 6.91s

末行：1 failed, 1 passed, 18 deselected in 6.91s
退出码：1

## 步骤二：还原

    python -m pytest -p no:cacheprovider

    MATRIX_CELLS=21 PASSED=21
    106 passed in 49.45s

末行：106 passed in 49.45s
退出码：0

## 观察

同一次运行里，test_acceptance_4（传一个明显过期的版本号）依然通过，因为前置比较
就能拦住它；只有真正同时持有同一版本号的并发用例会变红。两个用例守的是两件事：
前者守「错误版本号被拒」，后者守「同时写入只有一个赢」，缺后者就会留下静默覆盖。
