"""状态机与权限矩阵的单元测试。"""
from __future__ import annotations

import pytest

from app import permissions, state


@pytest.mark.parametrize("action", state.ACTION_NAMES)
def test_every_action_has_transition(action):
    sources, target = state.TRANSITIONS[action]
    assert sources
    assert target
    assert state.target_status(action) == target


@pytest.mark.parametrize(
    ("current_status", "action", "expected"),
    [
        ("draft", "confirm", True),
        ("returned", "confirm", True),
        ("pending_review", "submit_for_approval", True),
        ("pending_approval", "approve", True),
        ("pending_approval", "return", True),
        ("pending_approval", "reject", True),
        ("pending_review", "withdraw", True),
        ("pending_approval", "withdraw", True),
        ("approved", "adopt", True),
        ("draft", "approve", False),
        ("pending_review", "approve", False),
        ("approved", "approve", False),
        ("approved", "withdraw", False),
        ("rejected", "confirm", False),
        ("withdrawn", "adopt", False),
    ],
)
def test_can_transition(current_status, action, expected):
    assert state.can_transition(current_status, action) is expected


def test_editable_statuses_only_pending_review():
    assert state.EDITABLE_STATUSES == frozenset({state.STATUS_PENDING_REVIEW})


def test_matrix_covers_all_roles_and_actions():
    matrix = permissions.matrix()
    assert set(matrix) == set(permissions.ROLES)
    for role_row in matrix.values():
        assert set(role_row) == set(permissions.ACTIONS)


def test_matrix_rows_are_boolean():
    for role_row in permissions.matrix().values():
        for allowed in role_row.values():
            assert isinstance(allowed, bool)


#: 21 格的绝对期望值（逐格手写，不复用 permissions 的计算结果）。
#: 参数化矩阵测试比对「代码与声明是否自洽」，本表负责「声明本身是否符合交付约定」，
#: 两者缺一不可：只靠前者时，把权限写错仍然全绿。
EXPECTED_MATRIX = {
    "employee": {
        "confirm": True,
        "submit_for_approval": True,
        "approve": False,
        "return": False,
        "reject": False,
        "withdraw": True,
        "adopt": False,
    },
    "supervisor": {
        "confirm": True,
        "submit_for_approval": True,
        "approve": True,
        "return": True,
        "reject": True,
        "withdraw": False,
        "adopt": True,
    },
    "gateway_admin": {
        "confirm": True,
        "submit_for_approval": True,
        "approve": True,
        "return": True,
        "reject": True,
        "withdraw": True,
        "adopt": True,
    },
}


def test_matrix_matches_signed_off_expectations():
    """矩阵必须逐格等于交付约定的绝对期望值（21 格）。"""
    expected_cells = sum(len(row) for row in EXPECTED_MATRIX.values())
    assert expected_cells == 21
    assert permissions.matrix() == EXPECTED_MATRIX


@pytest.mark.parametrize("role", sorted(EXPECTED_MATRIX))
@pytest.mark.parametrize("action", list(EXPECTED_MATRIX["employee"]))
def test_single_cell_matches_expectation(role, action):
    assert permissions.is_allowed(role, action) is EXPECTED_MATRIX[role][action]


def test_gateway_admin_can_do_every_action():
    for action in permissions.ACTIONS:
        assert permissions.is_allowed(permissions.ROLE_GATEWAY_ADMIN, action)


def test_employee_cannot_approve():
    assert not permissions.is_allowed(permissions.ROLE_EMPLOYEE, state.ACTION_APPROVE)


def test_employee_can_withdraw():
    assert permissions.is_allowed(permissions.ROLE_EMPLOYEE, state.ACTION_WITHDRAW)
