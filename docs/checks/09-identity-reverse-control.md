# 09 反向对照：把验签改成恒真

目的：证明身份验签的用例真的在守着「身份不能自报」，而不是无论校验怎么写都绿。

## 步骤一：改坏

把 app/identity.py 的 verify_actor_token 改成不验签、并接受只有 actor_id 的明文头
（等价于 const return True）：

    改前（节选，校验真的执行）：
        actor_id, issued_at, signature = _parse(token)
        current = int(time.time()) if now is None else int(now)
        if abs(current - issued_at) > tolerance_seconds:
            raise ActorTokenExpiredError(...)
        expected = _signature(actor_id, issued_at, signing_key)
        if not hmac.compare_digest(expected, signature):
            raise InvalidActorTokenError(...)
        return ActorToken(actor_id=actor_id, issued_at=issued_at)

    改后（缺陷版，14 行校验被换成 4 行放行）：
        if _SEPARATOR not in token:
            return ActorToken(actor_id=token, issued_at=0)
        actor_id, issued_at, _signature_presented = _parse(token)
        return ActorToken(actor_id=actor_id, issued_at=issued_at)

运行身份用例：

    python -m pytest tests/test_identity_token.py -p no:cacheprovider

末行：

    7 failed, 4 passed in 53.02s

变红的用例（原期望 401，缺陷版返回 200 或不再抛错）：

    FAILED tests/test_identity_token.py::test_tampered_signature_is_401
    FAILED tests/test_identity_token.py::test_signature_bound_to_another_actor_is_401
    FAILED tests/test_identity_token.py::test_expired_token_is_401
    FAILED tests/test_identity_token.py::test_future_token_beyond_tolerance_is_401
    FAILED tests/test_identity_token.py::test_plain_actor_header_is_401
    FAILED tests/test_identity_token.py::test_error_body_does_not_echo_signature_or_key
    FAILED tests/test_identity_token.py::test_verify_rejects_token_signed_with_another_key

退出码：1

其中 test_signature_bound_to_another_actor_is_401 的失败原文最能说明问题：

    E       assert 200 == 401
    E        +  where 200 = <Response [200 OK]>.status_code

即：拿员工的签名配上主管的 actor_id，缺陷版直接放行成 200——这正是「明文角色头
谁都能冒充」的形态。

## 步骤二：还原

把校验代码改回原样后运行同一组用例：

    11 passed in 23.48s

再跑全量：

    MATRIX_CELLS=28 PASSED=28
    133 passed in 24.26s

末行：133 passed in 24.26s
退出码：0

## 结论

验签的每条失败分支都有独立用例守着，且这些用例不是「自证」——它们既不从
app.identity 取期望结果，也不依赖矩阵或状态机，改坏校验会直接变红。测试里的
令牌由 tests/helpers.py 的 actor_headers 现签，密钥从环境变量读，没有硬编码字面量。