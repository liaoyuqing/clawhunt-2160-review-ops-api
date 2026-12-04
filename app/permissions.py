"""角色 × 动作 权限矩阵。

这是权限矩阵的唯一事实来源：README 中的表格、tests 里的参数化逐格测试
都从本模块取数据，文档与代码不可能漂移。

角色：
    employee      普通员工
    supervisor    主管
    gateway_admin 网关管理员

跨 site 的访问不在权限层判定，而是在数据域过滤层判定为 404，见
app.services.review。
"""
from __future__ import annotations

from app.state import (
    ACTION_ADOPT,
    ACTION_APPROVE,
    ACTION_CONFIRM,
    ACTION_REJECT,
    ACTION_RETURN,
    ACTION_SUBMIT_FOR_APPROVAL,
    ACTION_WITHDRAW,
)

ROLE_EMPLOYEE = "employee"
ROLE_SUPERVISOR = "supervisor"
ROLE_GATEWAY_ADMIN = "gateway_admin"

ROLES: tuple[str, ...] = (ROLE_EMPLOYEE, ROLE_SUPERVISOR, ROLE_GATEWAY_ADMIN)

# 角色中文名，用于 README 表格与文档。
ROLE_LABELS: dict[str, str] = {
    ROLE_EMPLOYEE: "普通员工",
    ROLE_SUPERVISOR: "主管",
    ROLE_GATEWAY_ADMIN: "网关管理员",
}

# 动作中文名，用于 README 表格与文档。
ACTION_LABELS: dict[str, str] = {
    ACTION_CONFIRM: "确认",
    ACTION_SUBMIT_FOR_APPROVAL: "提交审批",
    ACTION_APPROVE: "审批通过",
    ACTION_RETURN: "退回",
    ACTION_REJECT: "驳回",
    ACTION_WITHDRAW: "撤回",
    ACTION_ADOPT: "采纳",
}

# 角色 -> 允许执行的动作集合。
ROLE_ACTIONS: dict[str, frozenset[str]] = {
    ROLE_EMPLOYEE: frozenset(
        {ACTION_CONFIRM, ACTION_SUBMIT_FOR_APPROVAL, ACTION_WITHDRAW}
    ),
    ROLE_SUPERVISOR: frozenset(
        {
            ACTION_CONFIRM,
            ACTION_SUBMIT_FOR_APPROVAL,
            ACTION_APPROVE,
            ACTION_RETURN,
            ACTION_REJECT,
            ACTION_ADOPT,
        }
    ),
    ROLE_GATEWAY_ADMIN: frozenset(
        {
            ACTION_CONFIRM,
            ACTION_SUBMIT_FOR_APPROVAL,
            ACTION_APPROVE,
            ACTION_RETURN,
            ACTION_REJECT,
            ACTION_WITHDRAW,
            ACTION_ADOPT,
        }
    ),
}

ACTIONS: tuple[str, ...] = (
    ACTION_CONFIRM,
    ACTION_SUBMIT_FOR_APPROVAL,
    ACTION_APPROVE,
    ACTION_RETURN,
    ACTION_REJECT,
    ACTION_WITHDRAW,
    ACTION_ADOPT,
)


def matrix() -> dict[str, dict[str, bool]]:
    """返回 role -> action -> allowed 的完整矩阵，供文档与测试共用。"""
    return {
        role: {action: (action in ROLE_ACTIONS.get(role, frozenset())) for action in ACTIONS}
        for role in ROLES
    }


def is_allowed(role: str, action: str) -> bool:
    """判断某角色是否允许执行某动作。"""
    return action in ROLE_ACTIONS.get(role, frozenset())
