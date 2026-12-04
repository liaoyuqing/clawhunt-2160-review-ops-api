"""复核草稿的显式状态机。

状态取值（与交付约定一致）：
    draft / pending_review / pending_approval / approved / returned / rejected
    / withdrawn / adopted

动作取值：
    confirm / submit_for_approval / approve / return / reject / withdraw / adopt

每个动作都明确列出允许的源状态与目标状态；不匹配时由调用方抛
app.errors.InvalidStateError（HTTP 409）。
"""
from __future__ import annotations

STATUS_DRAFT = "draft"
STATUS_PENDING_REVIEW = "pending_review"
STATUS_PENDING_APPROVAL = "pending_approval"
STATUS_APPROVED = "approved"
STATUS_RETURNED = "returned"
STATUS_REJECTED = "rejected"
STATUS_WITHDRAWN = "withdrawn"
STATUS_ADOPTED = "adopted"

ALL_STATUSES: tuple[str, ...] = (
    STATUS_DRAFT,
    STATUS_PENDING_REVIEW,
    STATUS_PENDING_APPROVAL,
    STATUS_APPROVED,
    STATUS_RETURNED,
    STATUS_REJECTED,
    STATUS_WITHDRAWN,
    STATUS_ADOPTED,
)

ACTION_CONFIRM = "confirm"
ACTION_SUBMIT_FOR_APPROVAL = "submit_for_approval"
ACTION_APPROVE = "approve"
ACTION_RETURN = "return"
ACTION_REJECT = "reject"
ACTION_WITHDRAW = "withdraw"
ACTION_ADOPT = "adopt"

# 动作 -> (允许的源状态集合, 目标状态)
TRANSITIONS: dict[str, tuple[frozenset[str], str]] = {
    ACTION_CONFIRM: (
        frozenset({STATUS_DRAFT, STATUS_RETURNED}),
        STATUS_PENDING_REVIEW,
    ),
    ACTION_SUBMIT_FOR_APPROVAL: (
        frozenset({STATUS_PENDING_REVIEW}),
        STATUS_PENDING_APPROVAL,
    ),
    ACTION_APPROVE: (
        frozenset({STATUS_PENDING_APPROVAL}),
        STATUS_APPROVED,
    ),
    ACTION_RETURN: (
        frozenset({STATUS_PENDING_APPROVAL}),
        STATUS_RETURNED,
    ),
    ACTION_REJECT: (
        frozenset({STATUS_PENDING_APPROVAL}),
        STATUS_REJECTED,
    ),
    ACTION_WITHDRAW: (
        frozenset({STATUS_PENDING_REVIEW, STATUS_PENDING_APPROVAL}),
        STATUS_WITHDRAWN,
    ),
    ACTION_ADOPT: (
        frozenset({STATUS_APPROVED}),
        STATUS_ADOPTED,
    ),
}

# 允许修改内容的草稿状态（需求约定：仅 pending_review）。
EDITABLE_STATUSES: frozenset[str] = frozenset({STATUS_PENDING_REVIEW})

# 动作枚举，供 OpenAPI 与文档使用。
ACTION_NAMES: tuple[str, ...] = (
    ACTION_CONFIRM,
    ACTION_SUBMIT_FOR_APPROVAL,
    ACTION_APPROVE,
    ACTION_RETURN,
    ACTION_REJECT,
    ACTION_WITHDRAW,
    ACTION_ADOPT,
)


#: 动作 -> 接口路径片段（路由注册与测试共用，避免两处各写一份而漂移）。
ACTION_PATHS: dict[str, str] = {
    ACTION_CONFIRM: "confirm",
    ACTION_SUBMIT_FOR_APPROVAL: "submit-for-approval",
    ACTION_APPROVE: "approve",
    ACTION_RETURN: "return",
    ACTION_REJECT: "reject",
    ACTION_WITHDRAW: "withdraw",
    ACTION_ADOPT: "adopt",
}


def allowed_sources(action: str) -> frozenset[str]:
    """返回某个动作允许的源状态集合；未知动作返回空集合。"""
    table = TRANSITIONS.get(action)
    return table[0] if table else frozenset()


def target_status(action: str) -> str | None:
    """返回某个动作的目标状态；未知动作返回 None。"""
    table = TRANSITIONS.get(action)
    return table[1] if table else None


def can_transition(current_status: str, action: str) -> bool:
    """判断当前状态是否允许执行该动作。"""
    return current_status in allowed_sources(action)
