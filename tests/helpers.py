"""测试侧的身份令牌构造。

签名密钥不写死在用例里：从环境变量 REVIEW_ACTOR_SIGNING_KEY 读取（与进程启动时
注入的是同一把），仓库里因此没有可被误用的固定凭据字面量，改密钥也不用改测试。
"""
from __future__ import annotations

import os
import time

from app.identity import sign_actor_token

SIGNING_KEY_ENV = "REVIEW_ACTOR_SIGNING_KEY"
CLOCK_TOLERANCE_ENV = "REVIEW_ACTOR_CLOCK_TOLERANCE_SECONDS"


def signing_key() -> str:
    """取本进程注入的签名密钥；缺失即报错，不回落到任何默认值。"""
    value = (os.environ.get(SIGNING_KEY_ENV) or "").strip()
    if not value:
        raise RuntimeError("测试需要环境变量 " + SIGNING_KEY_ENV)
    return value


def clock_tolerance() -> int:
    raw = (os.environ.get(CLOCK_TOLERANCE_ENV) or "").strip()
    if not raw:
        raise RuntimeError("测试需要环境变量 " + CLOCK_TOLERANCE_ENV)
    return int(raw)


def actor_headers(actor_id: str, ts: int | None = None) -> dict[str, str]:
    """构造一条合法签名的调用方令牌请求头。"""
    issued_at = int(time.time()) if ts is None else int(ts)
    token = sign_actor_token(actor_id, issued_at, signing_key())
    return {"X-Review-Actor": token}


def plain_actor_header(actor_id: str) -> dict[str, str]:
    """构造旧式明文头（只有 actor_id，没有时间戳与签名），用于反向用例。"""
    return {"X-Review-Actor": actor_id}


def tampered_headers(actor_id: str, *, ts: int | None = None) -> dict[str, str]:
    """签名被改过一位的令牌：除了最后一位 hex 翻转，其余与合法令牌一致。"""
    issued_at = int(time.time()) if ts is None else int(ts)
    token = sign_actor_token(actor_id, issued_at, signing_key())
    head, signature = token.rsplit(".", 1)
    flipped = ("0" if signature[-1] != "0" else "1")
    return {"X-Review-Actor": head + "." + signature[:-1] + flipped}