"""接口的请求 / 响应模型（Pydantic v2）。"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ContentPatchRequest(BaseModel):
    """PATCH 内容：必须带 lock_version。"""

    model_config = ConfigDict(extra="forbid")

    lock_version: int = Field(..., description="乐观锁版本，必须与当前一致")
    content: dict[str, Any] = Field(..., description="修改后的完整内容")
    comment: str | None = Field(default=None, max_length=500)


class ActionRequest(BaseModel):
    """所有状态机动作的统一请求体：必须带 lock_version。"""

    model_config = ConfigDict(extra="forbid")

    lock_version: int = Field(..., description="乐观锁版本，必须与当前一致")
    comment: str | None = Field(default=None, max_length=500)


class FieldDiff(BaseModel):
    """字段级差异：ai_content 与 current_content 逐字段比对。"""

    field: str
    ai_value: Any = None
    current_value: Any = None
    changed: bool


class ActionTimelineItem(BaseModel):
    """动作时间线里的一条留痕。"""

    id: uuid.UUID
    action: str
    actor_id: uuid.UUID
    actor_role: str
    from_status: str
    to_status: str
    comment: str | None = None
    lock_version_before: int
    lock_version_after: int
    created_at: datetime


class DraftSummary(BaseModel):
    """列表项。"""

    id: uuid.UUID
    title: str
    feature_code: str
    level: str
    status: str
    lock_version: int
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime


class ScopeInfo(BaseModel):
    """当前调用方的数据域。"""

    org_id: uuid.UUID
    site_id: uuid.UUID


class DraftListResponse(BaseModel):
    """列表响应：带分页信息与当前数据域。"""

    items: list[DraftSummary]
    page: int
    page_size: int
    total: int
    total_pages: int
    scope: ScopeInfo


class DraftDetail(BaseModel):
    """详情响应：含内容、字段级差异与动作时间线。"""

    id: uuid.UUID
    org_id: uuid.UUID
    site_id: uuid.UUID
    title: str
    feature_code: str
    level: str
    status: str
    lock_version: int
    ai_content: dict[str, Any]
    current_content: dict[str, Any]
    diff: list[FieldDiff]
    timeline: list[ActionTimelineItem]
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime


class ErrorBody(BaseModel):
    code: str
    message: str
    detail: dict[str, Any] = {}


class ErrorResponse(BaseModel):
    error: ErrorBody
