"""角色 × 动作 权限矩阵。

这是权限矩阵的唯一事实来源：README 中的表格、tests 里的参数化逐格测试、
scripts/render_matrix.py 与 scripts/offline_check.py 都从本模块取数据，
文档与代码不可能漂移。

矩阵 4 行 × 7 动作 = 28 格：
    employee      普通员工
    supervisor    主管
    gateway_admin 网关管理员
    other_site    其他 site 的员工

前三个角色的允许 / 拒绝在权限层判定（200 / 403）；other_site 这一行不在权限
层判定，而是在数据域过滤层判定为 404，见 app.services.review。期望状态码统一
由 expected_status() 给出，测试、渲染脚本与离线自检共用同一个口径。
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
ROLE_OTHER_SITE = "other_site"

ROLES: tuple[str, ...] = (ROLE_EMPLOYEE, ROLE_SUPERVISOR, ROLE_GATEWAY_ADMIN)

#: 权限矩阵的行。第四行是跨 site 身份，它撞的是数据域隔离，期望 404 而不是 403。
MATRIX_ROLES: tuple[str, ...] = ROLES + (ROLE_OTHER_SITE,)

# 角色中文名，用于 README 表格与文档。
ROLE_LABELS: dict[str, str] = {
    ROLE_EMPLOYEE: "普通员工",
    ROLE_SUPERVISOR: "主管",
    ROLE_GATEWAY_ADMIN: "网关管理员",
    ROLE_OTHER_SITE: "其他 site 的员工",
}

#: 矩阵一格的三种期望状态码。
STATUS_ALLOWED = 200
STATUS_FORBIDDEN = 403
STATUS_NOT_FOUND = 404

#: 状态码在 Markdown 表格里的写法，供 scripts/render_matrix.py 使用。
STATUS_LABELS: dict[int, str] = {
    STATUS_ALLOWED: "允许",
    STATUS_FORBIDDEN: "403",
    STATUS_NOT_FOUND: "404",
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


def expected_status(role: str, action: str) -> int:
    """矩阵一格的期望 HTTP 状态码。

    跨 site 身份一律 404（草稿在本 org + site 的数据域里查不到），其余角色按
    ROLE_ACTIONS 给出 200 / 403。
    """
    if role == ROLE_OTHER_SITE:
        return STATUS_NOT_FOUND
    return STATUS_ALLOWED if is_allowed(role, action) else STATUS_FORBIDDEN


def matrix_cells() -> list[tuple[str, str, int]]:
    """按 MATRIX_ROLES × ACTIONS 展开的 28 格，附带每格的期望状态码。"""
    return [
        (role, action, expected_status(role, action))
        for role in MATRIX_ROLES
        for action in ACTIONS
    ]


#: 矩阵总格数：4 行 × 7 动作 = 28。
MATRIX_CELL_COUNT: int = len(MATRIX_ROLES) * len(ACTIONS)