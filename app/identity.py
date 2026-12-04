"""调用方身份令牌的验签（单头自证）。

请求头 X-Review-Actor 的取值格式固定为三段：

    <actor_id>.<ts>.<sig>

其中 ts 是 unix 秒；sig 是 HMAC_SHA256(REVIEW_ACTOR_SIGNING_KEY, actor_id + "|" + ts)
的小写 hex。签名密钥只从环境变量读，代码里没有任何默认值；比对用
hmac.compare_digest，避免逐字节提前返回带来的时序差异。

验签回答的问题只有「这个 actor_id 的声明是不是密钥持有者签出来的」。它不回答
「该身份是否仍然在职、角色是否已经变更」——那属于 S2-IAM 的令牌签发与吊销，
本工单未实现，见 README 与交付正文的「边界与未覆盖」。

任何失败分支都只回错误码，不回显期望签名、时间戳或密钥。
"""
from __future__ import annotations

import hashlib
import hmac
import time
import uuid
from dataclasses import dataclass

from app.errors import ActorTokenExpiredError, InvalidActorTokenError

#: 调用方身份令牌所在的请求头（单头自证，不再额外读角色头）。
ACTOR_HEADER = "X-Review-Actor"

_SEPARATOR = "."
_SIG_HEX_LEN = 64


@dataclass(frozen=True)
class ActorToken:
    """验签通过的调用方声明。"""

    actor_id: str
    issued_at: int


def _signature(actor_id: str, issued_at: int, signing_key: str) -> str:
    message = (actor_id + "|" + str(issued_at)).encode("utf-8")
    return hmac.new(
        signing_key.encode("utf-8"), message, hashlib.sha256
    ).hexdigest()


def sign_actor_token(actor_id: str, issued_at: int, signing_key: str) -> str:
    """按同一规则签名。生产由 S2-IAM 签发，这里只给测试与联调构造令牌用。"""
    return _SEPARATOR.join(
        (actor_id, str(int(issued_at)), _signature(actor_id, int(issued_at), signing_key))
    )


def _parse(token: str) -> tuple[str, int, str]:
    """拆三段并做格式校验；格式不合格一律 401 INVALID_ACTOR_TOKEN。"""
    parts = token.split(_SEPARATOR)
    if len(parts) != 3:
        raise InvalidActorTokenError("调用方令牌格式不正确")
    raw_actor, raw_ts, raw_sig = parts
    if not raw_actor or not raw_ts or not raw_sig:
        raise InvalidActorTokenError("调用方令牌格式不正确")
    try:
        actor_id = str(uuid.UUID(raw_actor))
    except (ValueError, AttributeError, TypeError):
        raise InvalidActorTokenError("调用方令牌中的标识不合法") from None
    try:
        issued_at = int(raw_ts)
    except ValueError:
        raise InvalidActorTokenError("调用方令牌中的时间戳不合法") from None
    if len(raw_sig) != _SIG_HEX_LEN:
        raise InvalidActorTokenError("调用方令牌的签名格式不正确")
    try:
        int(raw_sig, 16)
    except ValueError:
        raise InvalidActorTokenError("调用方令牌的签名格式不正确") from None
    return actor_id, issued_at, raw_sig.lower()


def verify_actor_token(
    token: str,
    *,
    signing_key: str,
    tolerance_seconds: int,
    now: int | None = None,
) -> ActorToken:
    """校验令牌并返回调用方声明；任何一项不过都抛 401。

    检查顺序：格式 -> 时钟容差 -> 签名。先检查格式与时间是为了让「旧格式头」
    与「过期令牌」各自得到稳定错误码，而不是一律报签名错。
    """
    actor_id, issued_at, signature = _parse(token)

    current = int(time.time()) if now is None else int(now)
    if abs(current - issued_at) > tolerance_seconds:
        raise ActorTokenExpiredError(
            "调用方令牌已超出允许的时钟容差",
            {"tolerance_seconds": tolerance_seconds},
        )

    expected = _signature(actor_id, issued_at, signing_key)
    if not hmac.compare_digest(expected, signature):
        raise InvalidActorTokenError("调用方令牌签名不通过")

    return ActorToken(actor_id=actor_id, issued_at=issued_at)