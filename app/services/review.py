"""复核草稿的核心业务逻辑：数据域过滤、权限、状态机、乐观锁。"""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.errors import (
    ForbiddenError,
    InvalidStateError,
    NotFoundError,
    VersionConflictError,
)
from app.iam import Principal
from app.models import ReviewDraft, ReviewDraftAction
from app.permissions import is_allowed
from app.state import (
    ACTION_NAMES,
    EDITABLE_STATUSES,
    allowed_sources,
    can_transition,
    target_status,
)

#: 允许修改草稿内容的角色白名单（内容修改不属于七动作矩阵，单独约定）。
CONTENT_EDITOR_ROLES: frozenset[str] = frozenset({"employee", "supervisor", "gateway_admin"})

#: 列表页取值。
BOX_TO_REVIEW = "to_review"
BOX_TO_APPROVE = "to_approve"
BOX_DRAFTED_BY_ME = "drafted_by_me"
BOX_VALUES: tuple[str, ...] = (BOX_TO_REVIEW, BOX_TO_APPROVE, BOX_DRAFTED_BY_ME)


def _scope_conditions(principal: Principal) -> list[Any]:
    """数据域过滤：只允许本 org 本 site 的未删除数据。"""
    return [
        ReviewDraft.org_id == principal.org_id,
        ReviewDraft.site_id == principal.site_id,
        ReviewDraft.deleted_at.is_(None),
    ]


def load_in_scope(session: Session, principal: Principal, draft_id: uuid.UUID) -> ReviewDraft:
    """按数据域加载草稿；不存在（含跨 site）统一返回 404。"""
    conditions = _scope_conditions(principal) + [ReviewDraft.id == draft_id]
    draft = session.scalar(select(ReviewDraft).where(*conditions))
    if draft is None:
        raise NotFoundError("复核草稿不存在或不在当前数据域内", {"draft_id": str(draft_id)})
    return draft


def check_lock_version(draft: ReviewDraft, provided: int) -> None:
    """乐观锁前置校验；不一致返回 409 VERSION_CONFLICT。

    这一步只是让绝大多数冲突在写库前就带着准确 detail 返回。真正的并发安全
    由 bump_version 的条件更新兜底：两个请求同时读到同一个版本时，只有一个
    能命中 WHERE lock_version = ?，另一个 rowcount 为 0，同样返回 409。
    """
    if provided != draft.lock_version:
        raise VersionConflictError(expected=draft.lock_version, provided=provided)


def bump_version(session: Session, draft: ReviewDraft, provided: int, **values: Any) -> None:
    """以条件更新推进 lock_version，避免并发下的丢失更新。

    同时更新 lock_version 与本次要写的列，WHERE 带上旧版本号：只有命中一行的
    请求才算成功，其余请求一律 409 VERSION_CONFLICT。
    """
    from sqlalchemy import update

    stmt = (
        update(ReviewDraft)
        .where(
            ReviewDraft.id == draft.id,
            ReviewDraft.lock_version == provided,
            ReviewDraft.deleted_at.is_(None),
        )
        .values(lock_version=provided + 1, **values)
    )
    result = session.execute(stmt)
    if result.rowcount != 1:
        session.refresh(draft)
        raise VersionConflictError(expected=draft.lock_version, provided=provided)
    draft.lock_version = provided + 1
    for key, value in values.items():
        setattr(draft, key, value)


def require_role(principal: Principal, action: str) -> None:
    """权限校验；无权返回 403 FORBIDDEN。"""
    if not any(is_allowed(role, action) for role in principal.roles):
        allowed = sorted(
            {act for role in principal.roles for act in (allowed_role_actions(role))}
        )
        raise ForbiddenError(
            "当前角色无权执行该操作",
            {"action": action, "actor_roles": sorted(principal.roles), "allowed_actions": allowed},
        )


def allowed_role_actions(role: str) -> set[str]:
    """某个角色被允许的全部动作，用于错误详情。"""
    from app.permissions import ROLE_ACTIONS

    return set(ROLE_ACTIONS.get(role, frozenset()))


def load_schema_for(settings) -> dict[str, Any]:
    """读取内容 schema（路径来自环境变量，不设默认值）。"""
    from app.content_schema import load_schema

    schema_file = getattr(settings, "content_schema_file", None)
    return load_schema(schema_file)

def compute_diff(ai_content: dict[str, Any], current_content: dict[str, Any]) -> list[dict[str, Any]]:
    """字段级差异：取两侧键的并集，逐字段比对。"""
    rows: list[dict[str, Any]] = []
    for key in sorted(set(ai_content) | set(current_content)):
        in_ai = key in ai_content
        in_cur = key in current_content
        ai_value = ai_content.get(key)
        cur_value = current_content.get(key)
        rows.append(
            {
                "field": key,
                "ai_value": ai_value,
                "current_value": cur_value,
                "changed": (in_ai != in_cur) or ai_value != cur_value,
            }
        )
    return rows


def list_drafts(
    session: Session,
    principal: Principal,
    status: str | None,
    level: str | None,
    feature_code: str | None,
    box: str | None,
    page: int,
    page_size: int,
) -> dict[str, Any]:
    """分页查询本 org 本 site 的复核草稿。"""
    conditions = _scope_conditions(principal)

    if status:
        conditions.append(ReviewDraft.status == status)
    if level:
        conditions.append(ReviewDraft.level == level)
    if feature_code:
        conditions.append(ReviewDraft.feature_code == feature_code)
    if box == BOX_TO_REVIEW:
        conditions.append(ReviewDraft.status == "pending_review")
    elif box == BOX_TO_APPROVE:
        conditions.append(ReviewDraft.status == "pending_approval")
    elif box == BOX_DRAFTED_BY_ME:
        conditions.append(ReviewDraft.created_by == principal.actor_id)

    total = session.scalar(select(func.count()).select_from(ReviewDraft).where(*conditions)) or 0
    offset = (page - 1) * page_size
    rows = session.scalars(
        select(ReviewDraft)
        .where(*conditions)
        .order_by(ReviewDraft.updated_at.desc(), ReviewDraft.id.desc())
        .offset(offset)
        .limit(page_size)
    ).all()

    total_pages = (total + page_size - 1) // page_size
    return {
        "items": [draft_summary(row) for row in rows],
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": total_pages,
        "scope": {"org_id": principal.org_id, "site_id": principal.site_id},
    }


def draft_summary(draft: ReviewDraft) -> dict[str, Any]:
    """列表项序列化。"""
    return {
        "id": draft.id,
        "title": draft.title,
        "feature_code": draft.feature_code,
        "level": draft.level,
        "status": draft.status,
        "lock_version": draft.lock_version,
        "created_by": draft.created_by,
        "created_at": draft.created_at,
        "updated_at": draft.updated_at,
    }


def draft_detail(draft: ReviewDraft, timeline: list[ReviewDraftAction]) -> dict[str, Any]:
    """详情序列化：含字段级差异与动作时间线。"""
    return {
        "id": draft.id,
        "org_id": draft.org_id,
        "site_id": draft.site_id,
        "title": draft.title,
        "feature_code": draft.feature_code,
        "level": draft.level,
        "status": draft.status,
        "lock_version": draft.lock_version,
        "ai_content": draft.ai_content,
        "current_content": draft.current_content,
        "diff": compute_diff(draft.ai_content, draft.current_content),
        "timeline": [action_item(item) for item in timeline],
        "created_by": draft.created_by,
        "created_at": draft.created_at,
        "updated_at": draft.updated_at,
    }


def action_item(item: ReviewDraftAction) -> dict[str, Any]:
    """时间线条目序列化。"""
    return {
        "id": item.id,
        "action": item.action,
        "actor_id": item.actor_id,
        "actor_role": item.actor_role,
        "from_status": item.from_status,
        "to_status": item.to_status,
        "comment": item.comment,
        "lock_version_before": item.lock_version_before,
        "lock_version_after": item.lock_version_after,
        "created_at": item.created_at,
    }


def load_timeline(session: Session, draft_id: uuid.UUID) -> list[ReviewDraftAction]:
    """按创建时间正序返回动作时间线。"""
    return list(
        session.scalars(
            select(ReviewDraftAction)
            .where(
                ReviewDraftAction.draft_id == draft_id,
                ReviewDraftAction.deleted_at.is_(None),
            )
            .order_by(ReviewDraftAction.created_at.asc(), ReviewDraftAction.id.asc())
        ).all()
    )


def patch_content(
    session: Session,
    principal: Principal,
    draft: ReviewDraft,
    lock_version: int,
    content: dict[str, Any],
    comment: str | None,
    schema: dict[str, Any],
) -> None:
    """修改内容：仅 pending_review 允许，改后按 schema 再校验。"""
    check_lock_version(draft, lock_version)

    if not any(role in CONTENT_EDITOR_ROLES for role in principal.roles):
        raise ForbiddenError(
            "当前角色无权修改草稿内容",
            {"actor_roles": sorted(principal.roles)},
        )

    if draft.status not in EDITABLE_STATUSES:
        raise InvalidStateError(
            draft.status,
            "patch_content",
            sorted(EDITABLE_STATUSES),
        )

    from app.content_schema import validate_content

    validate_content(content, schema)

    bump_version(
        session,
        draft,
        lock_version,
        current_content=content,
        updated_by=principal.actor_id,
    )
    session.add(
        ReviewDraftAction(
            org_id=draft.org_id,
            site_id=draft.site_id,
            draft_id=draft.id,
            action="patch_content",
            actor_id=principal.actor_id,
            actor_role=",".join(sorted(principal.roles)),
            from_status=draft.status,
            to_status=draft.status,
            comment=comment,
            lock_version_before=lock_version,
            lock_version_after=draft.lock_version,
            created_by=principal.actor_id,
        )
    )


def perform_action(
    session: Session,
    principal: Principal,
    draft: ReviewDraft,
    action: str,
    lock_version: int,
    comment: str | None,
) -> None:
    """执行一次状态机动作：乐观锁 -> 权限 -> 状态 -> 落库。"""
    check_lock_version(draft, lock_version)
    require_role(principal, action)

    if not can_transition(draft.status, action):
        raise InvalidStateError(draft.status, action, sorted(allowed_sources(action)))

    from_status = draft.status
    to_status = target_status(action)
    bump_version(
        session,
        draft,
        lock_version,
        status=to_status,
        updated_by=principal.actor_id,
    )

    session.add(
        ReviewDraftAction(
            org_id=draft.org_id,
            site_id=draft.site_id,
            draft_id=draft.id,
            action=action,
            actor_id=principal.actor_id,
            actor_role=",".join(sorted(principal.roles)),
            from_status=from_status,
            to_status=to_status,
            comment=comment,
            lock_version_before=lock_version,
            lock_version_after=draft.lock_version,
            created_by=principal.actor_id,
        )
    )


__all__ = [
    "ACTION_NAMES",
    "BOX_VALUES",
    "CONTENT_EDITOR_ROLES",
    "allowed_role_actions",
    "action_item",
    "check_lock_version",
    "compute_diff",
    "draft_detail",
    "draft_summary",
    "list_drafts",
    "load_in_scope",
    "load_timeline",
    "patch_content",
    "perform_action",
    "require_role",
]
