"""FastAPI 依赖：配置、数据库会话、调用方身份。

身份解析分两步，顺序不能颠倒：
  1. app.identity 验签（HMAC + 时钟容差 + 常量时间比对），失败即 401；
  2. 验签通过后再到 S2-IAM 接口桩里查 org / site / roles，查不到同样 401。

第 2 步只负责「这个 actor 属于哪个数据域、有什么角色」，不参与验签——桩目录
文件即使被读到，也不能用来伪造一个没签名的身份。
"""
from __future__ import annotations

from typing import Iterator

from fastapi import Request
from sqlalchemy.orm import Session

from app.config import Settings
from app.errors import UnauthenticatedError
from app.iam import Principal, StubIdentityService
from app.identity import ACTOR_HEADER, verify_actor_token

__all__ = ["ACTOR_HEADER", "get_principal", "get_session", "get_settings", "get_identity_service"]


def get_settings(request: Request) -> Settings:
    """从应用状态里取启动时解析好的配置。"""
    return request.app.state.settings


def get_identity_service(request: Request) -> StubIdentityService:
    """取当前生效的 S2-IAM 接口桩。"""
    return request.app.state.identity_service


def get_principal(request: Request) -> Principal:
    """验签并解析调用方身份。

    没有令牌、令牌格式不对、签名不通过、超出时钟容差、桩目录里查不到，
    五种情况一律 401，且不会回退成匿名放行。
    """
    raw = (request.headers.get(ACTOR_HEADER) or "").strip()
    if not raw:
        raise UnauthenticatedError("缺少调用方身份令牌")

    settings = get_settings(request)
    token = verify_actor_token(
        raw,
        signing_key=settings.actor_signing_key,
        tolerance_seconds=settings.actor_clock_tolerance_seconds,
    )

    service = get_identity_service(request)
    return service.resolve(token.actor_id)


def get_session(request: Request) -> Iterator[Session]:
    """每个请求一个数据库会话，结束后关闭。"""
    factory = request.app.state.session_factory
    session = factory()
    try:
        yield session
    finally:
        session.close()