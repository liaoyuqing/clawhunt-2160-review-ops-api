"""FastAPI 依赖：配置、数据库会话、调用方身份。"""
from __future__ import annotations

from typing import Iterator

from fastapi import Request
from sqlalchemy.orm import Session

from app.config import Settings
from app.iam import Principal, StubIdentityService

#: 调用方身份所在的请求头。
ACTOR_HEADER = "X-Review-Actor"


def get_settings(request: Request) -> Settings:
    """从应用状态里取启动时解析好的配置。"""
    return request.app.state.settings


def get_identity_service(request: Request) -> StubIdentityService:
    """取当前生效的 S2-IAM 接口桩。"""
    return request.app.state.identity_service


def get_principal(request: Request) -> Principal:
    """解析调用方身份；缺失或未知返回 401。"""
    raw = request.headers.get(ACTOR_HEADER, "")
    service = get_identity_service(request)
    return service.resolve(raw.strip())


def get_session(request: Request) -> Iterator[Session]:
    """每个请求一个数据库会话，结束后关闭。"""
    factory = request.app.state.session_factory
    session = factory()
    try:
        yield session
    finally:
        session.close()
