"""复核操作接口路由。

路径：
    GET    /api/review/drafts
    GET    /api/review/drafts/{draft_id}
    PATCH  /api/review/drafts/{draft_id}/content
    POST   /api/review/drafts/{draft_id}/confirm
    POST   /api/review/drafts/{draft_id}/submit-for-approval
    POST   /api/review/drafts/{draft_id}/approve
    POST   /api/review/drafts/{draft_id}/return
    POST   /api/review/drafts/{draft_id}/reject
    POST   /api/review/drafts/{draft_id}/withdraw
    POST   /api/review/drafts/{draft_id}/adopt

七个动作各自注册成独立路由（而不是一个通配路径），这样 OpenAPI 文档里
每个动作都有条目，审核方可以直接按动作核对权限矩阵。
"""
from __future__ import annotations

import uuid
from typing import Callable

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app import state
from app.config import Settings
from app.deps import get_principal, get_session, get_settings
from app.iam import Principal
from app.permissions import ACTION_LABELS
from app.schemas import (
    ActionRequest,
    ContentPatchRequest,
    DraftDetail,
    DraftListResponse,
)
from app.services import review

router = APIRouter(prefix="/api/review", tags=["review"])


@router.get("/drafts", response_model=DraftListResponse)
def list_drafts(
    status_filter: str | None = Query(default=None, alias="status"),
    level: str | None = Query(default=None),
    feature_code: str | None = Query(default=None),
    box: str | None = Query(default=None, pattern="^(to_review|to_approve|drafted_by_me)$"),
    page: int = Query(default=1, ge=1, description="页码，从 1 开始"),
    page_size: int | None = Query(default=None, ge=1, description="每页条数，缺省取配置值"),
    settings: Settings = Depends(get_settings),
    principal: Principal = Depends(get_principal),
    session: Session = Depends(get_session),
) -> dict:
    """分页查询本 org 本 site 的复核草稿。"""
    size = page_size if page_size is not None else settings.page_size
    size = min(size, settings.max_page_size)
    return review.list_drafts(
        session=session,
        principal=principal,
        status=status_filter,
        level=level,
        feature_code=feature_code,
        box=box,
        page=page,
        page_size=size,
    )


@router.get("/drafts/{draft_id}", response_model=DraftDetail)
def get_draft(
    draft_id: uuid.UUID,
    principal: Principal = Depends(get_principal),
    session: Session = Depends(get_session),
) -> dict:
    """草稿详情：含 ai_content、current_content、字段级差异与动作时间线。"""
    draft = review.load_in_scope(session, principal, draft_id)
    timeline = review.load_timeline(session, draft.id)
    return review.draft_detail(draft, timeline)


@router.patch("/drafts/{draft_id}/content", response_model=DraftDetail)
def patch_draft_content(
    draft_id: uuid.UUID,
    payload: ContentPatchRequest,
    principal: Principal = Depends(get_principal),
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> dict:
    """修改草稿内容：仅 pending_review 可改，改完按 schema 再校验（不合格 422）。"""
    schema = review.load_schema_for(settings)
    draft = review.load_in_scope(session, principal, draft_id)
    review.patch_content(
        session=session,
        principal=principal,
        draft=draft,
        lock_version=payload.lock_version,
        content=payload.content,
        comment=payload.comment,
        schema=schema,
    )
    session.commit()
    timeline = review.load_timeline(session, draft.id)
    return review.draft_detail(draft, timeline)


def _make_action_endpoint(action: str) -> Callable[[uuid.UUID, ActionRequest, Principal, Session], dict]:
    """为某个状态机动作生成端点函数。

    端点之间只有 action 不同，其余流程完全一致：加载 -> 状态机 -> 落库 -> 回读。
    """

    def endpoint(
        draft_id: uuid.UUID,
        payload: ActionRequest,
        principal: Principal = Depends(get_principal),
        session: Session = Depends(get_session),
    ) -> dict:
        draft = review.load_in_scope(session, principal, draft_id)
        review.perform_action(
            session=session,
            principal=principal,
            draft=draft,
            action=action,
            lock_version=payload.lock_version,
            comment=payload.comment,
        )
        session.commit()
        timeline = review.load_timeline(session, draft.id)
        return review.draft_detail(draft, timeline)

    endpoint.__name__ = "action_" + action
    endpoint.__doc__ = ACTION_LABELS.get(action, action) + "：" + action
    return endpoint


for _action, _slug in state.ACTION_PATHS.items():
    router.add_api_route(
        "/drafts/{draft_id}/" + _slug,
        _make_action_endpoint(_action),
        methods=["POST"],
        response_model=DraftDetail,
        name="action_" + _action,
        summary=ACTION_LABELS.get(_action, _action),
        description="状态机动作 " + _action + "，必须携带当前 lock_version。",
    )
