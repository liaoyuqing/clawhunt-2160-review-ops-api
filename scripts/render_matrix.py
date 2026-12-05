"""把 app.permissions 的真实矩阵渲染成 Markdown 表格。

README 里的表格由本脚本生成，因此文档与代码同源，不会漂移。矩阵共 4 行
（三个角色 + 其他 site 的员工）× 7 个动作 = 28 格。
"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def main() -> int:
    from app import permissions

    header = "| 角色 \\ 动作 | " + " | ".join(
        permissions.ACTION_LABELS[action] for action in permissions.ACTIONS
    ) + " |"
    separator = "| --- | " + " | ".join("---" for _ in permissions.ACTIONS) + " |"

    print(header)
    print(separator)
    counts = {
        permissions.STATUS_ALLOWED: 0,
        permissions.STATUS_FORBIDDEN: 0,
        permissions.STATUS_NOT_FOUND: 0,
    }
    for role in permissions.MATRIX_ROLES:
        row = "| " + permissions.ROLE_LABELS[role] + " | "
        marks = []
        for action in permissions.ACTIONS:
            expected = permissions.expected_status(role, action)
            counts[expected] = counts.get(expected, 0) + 1
            marks.append(permissions.STATUS_LABELS[expected])
        row += " | ".join(marks) + " |"
        print(row)

    cells = permissions.MATRIX_CELL_COUNT
    print()
    print("MATRIX_CELLS=" + str(cells))
    print(
        "ALLOWED=" + str(counts[permissions.STATUS_ALLOWED])
        + " DENIED=" + str(counts[permissions.STATUS_FORBIDDEN])
        + " NOT_FOUND=" + str(counts[permissions.STATUS_NOT_FOUND])
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
