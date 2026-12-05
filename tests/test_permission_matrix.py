"""权限矩阵逐格测试（验收标准 1）。

矩阵 = 4 行 × 7 个动作 = 28 格：三个可登录角色（普通员工 / 主管 / 网关管理员）
与「其他 site 的员工」。每格独立准备一个状态合法的草稿，再以该身份调用对应
动作接口：允许则 200 且落到目标状态，越权则 403 FORBIDDEN，跨 site 则 404
NOT_FOUND（数据域隔离先于权限判定）。

期望状态码与格子清单都来自 app.permissions.matrix_cells()，README 表格与
scripts/render_matrix.py 用的也是同一份数据，文档、测试、渲染脚本不会漂移。

末行由 conftest.pytest_terminal_summary 打印 MATRIX_CELLS=28 PASSED=28。
"""
from __future__ import annotations

import pytest

from app import permissions, state
from tests.constants import ACTOR_OTHER_SITE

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
    permissions.ROLE_OTHER_SITE: ACTOR_OTHER_SITE,
}

MATRIX = permissions.matrix_cells()


@pytest.mark.matrix_cell
@pytest.mark.parametrize(
    ("role", "action", "expected_status"),
    MATRIX,
    ids=[f"{role}-{action}" for role, action, _ in MATRIX],
)
def test_matrix_cell(client, headers, make_draft, role, action, expected_status):
    """权限矩阵的一格：期望状态码与 app.permissions 逐格对齐。"""
    draft = make_draft(status=SOURCE_STATUS_FOR_ACTION[action])
    response = client.post(
        f"/api/review/drafts/{draft.id}/{state.ACTION_PATHS[action]}",
        json={"lock_version": draft.lock_version, "comment": "矩阵测试"},
        headers=headers(ACTOR_BY_ROLE[role]),
    )
    if expected_status == permissions.STATUS_ALLOWED:
        assert response.status_code == 200, response.text
        assert response.json()["status"] == state.target_status(action)
    elif expected_status == permissions.STATUS_FORBIDDEN:
        assert response.status_code == 403, response.text
        assert response.json()["error"]["code"] == "FORBIDDEN"
    else:
        assert expected_status == permissions.STATUS_NOT_FOUND
        assert response.status_code == 404, response.text
        assert response.json()["error"]["code"] == "NOT_FOUND"


def test_matrix_cell_count_matches_source():
    """格数必须与 app.permissions 的真实矩阵一致：4 行 × 7 动作 = 28。"""
    assert len(MATRIX) == permissions.MATRIX_CELL_COUNT == 28
    assert len(permissions.MATRIX_ROLES) * len(permissions.ACTIONS) == 28
