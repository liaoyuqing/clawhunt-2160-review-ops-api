"""统一错误模型：所有非 2xx 都返回同样的信封。"""
from __future__ import annotations

from typing import Any


class ApiError(Exception):
    """接口错误：带 HTTP 状态码与机器可读 code。"""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        detail: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.detail = detail or {}


class NotFoundError(ApiError):
    def __init__(self, message: str = "资源不存在或不在当前数据域内", detail: dict[str, Any] | None = None) -> None:
        super().__init__(404, "NOT_FOUND", message, detail)


class ForbiddenError(ApiError):
    def __init__(self, message: str = "当前角色无权执行该操作", detail: dict[str, Any] | None = None) -> None:
        super().__init__(403, "FORBIDDEN", message, detail)


class UnauthenticatedError(ApiError):
    def __init__(self, message: str = "缺少或无效的调用方身份", detail: dict[str, Any] | None = None) -> None:
        super().__init__(401, "UNAUTHENTICATED", message, detail)


class InvalidActorTokenError(ApiError):
    """调用方令牌格式不对或签名不通过。

    错误详情里不出现期望签名、时间戳或密钥，避免把校验细节回显给调用方。
    """

    def __init__(self, message: str = "调用方令牌无效", detail: dict[str, Any] | None = None) -> None:
        super().__init__(401, "INVALID_ACTOR_TOKEN", message, detail)


class ActorTokenExpiredError(ApiError):
    """调用方令牌超出允许的时钟容差。"""

    def __init__(self, message: str = "调用方令牌已过期", detail: dict[str, Any] | None = None) -> None:
        super().__init__(401, "ACTOR_TOKEN_EXPIRED", message, detail)


class VersionConflictError(ApiError):
    """乐观锁冲突：请求带的 lock_version 与库里的不一致。"""

    def __init__(self, expected: int, provided: int) -> None:
        super().__init__(
            409,
            "VERSION_CONFLICT",
            "lock_version 已过期，请重新读取后再提交",
            {"expected_lock_version": expected, "provided_lock_version": provided},
        )


class InvalidStateError(ApiError):
    """状态机不允许该动作。"""

    def __init__(self, current_status: str, action: str, allowed: list[str]) -> None:
        super().__init__(
            409,
            "INVALID_STATE",
            f"当前状态 {current_status} 不允许执行 {action}",
            {"current_status": current_status, "action": action, "allowed_source_statuses": allowed},
        )


class ContentSchemaError(ApiError):
    """修改后的内容不符合 schema。"""

    def __init__(self, errors: list[dict[str, Any]]) -> None:
        super().__init__(
            422,
            "CONTENT_SCHEMA_INVALID",
            "修改后的内容未通过 schema 校验",
            {"errors": errors},
        )
