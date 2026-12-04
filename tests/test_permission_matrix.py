"""权限矩阵逐格测试（验收标准 1）。

矩阵 = 3 个角色 × 7 个动作 = 21 格。每格独立准备一个状态合法的草稿，
再以该角色调用对应动作接口：允许则 200，越权则 403。

「其他 site 的员工」不是权限矩阵里的一格，它属于数据域隔离，期望结果是 404，
由 tests/test_api.py 的验收标准 2 单独覆盖。

末行由 conftest.pytest_terminal_summary 打印 MATRIX_CELLS=21 PASSED=21。
"""
from __future__ import annotations

import pytest

from app import permissions, state

#: 动作 -> 合法源状态（保证「允许」这一格走完状态机拿到 200）。
SOURCE_STATUS_FOR_ACTION = {
    state.ACTION_CONFIRM: state.STATUS_DRAFT,
    state.ACTION_SUBMIT_FOR_APPROVAL: state.STATUS_PENDING_REVIEW,
    state.ACTION_APPROVE: state.STATUS_PENDING_APPROVAL,
    state.ACTION_RETURN: state.STATUS_PENDING_APPROVAL,
    state.ACTION_REJECT: state.STATUS_PENDING_APPROVAL,
    state.ACTION_WITHDRAW: state.STATUS_PENDING_REVIEW,
    state.ACTION_ADOPT: state.STATUS_APPROVED,
}

ACTOR_BY_ROLE = {
    permissions.ROLE_EMPLOYEE: "3f1c9a20-7d41-4c88-9b02-1a2b3c4d5e01",
    permissions.ROLE_SUPERVISOR: "3f1c9a20-7d41-4c88-9b02-1a2b3c4d5e02",
    permissions.ROLE_GATEWAY_ADMIN: "3f1c9a20-7d41-4c88-9b02-1a2b3c4d5e03",
}

MATRIX = [
    (role, action, permissions.is_allowed(role, action))
    for role in permissions.ROLES
    for action in permissions.ACTIONS
]


@pytest.mark.matrix_cell
@pytest.mark.parametrize(
    ("role", "action", "expected_allowed"),
    MATRIX,
    ids=[f"{role}-{action}" for role, action, _ in MATRIX],
)
def test_matrix_cell(client, headers, make_draft, role, action, expected_allowed):
    """权限矩阵的一格：期望结果与 ROLE_ACTIONS 逐格对齐。"""
    draft = make_draft(status=SOURCE_STATUS_FOR_ACTION[action])
    response = client.post(
        f"/api/review/drafts/{draft.id}/{state.ACTION_PATHS[action]}",
        json={"lock_version": draft.lock_version, "comment": "矩阵测试"},
        headers=headers(ACTOR_BY_ROLE[role]),
    )
    if expected_allowed:
        assert response.status_code == 200, response.text
        assert response.json()["status"] == state.target_status(action)
    else:
        assert response.status_code == 403, response.text
        assert response.json()["error"]["code"] == "FORBIDDEN"


def test_matrix_cell_count_matches_source():
    """格数必须与 app.permissions 的真实矩阵一致。"""
    assert len(MATRIX) == len(permissions.ROLES) * len(permissions.ACTIONS) == 21
