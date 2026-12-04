"""把 app.permissions 的真实矩阵渲染成 Markdown 表格。

README 里的表格由本脚本生成，因此文档与代码同源，不会漂移。
"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def main() -> int:
    from app import permissions

    table = permissions.matrix()
    header = "| 角色 \\ 动作 | " + " | ".join(
        permissions.ACTION_LABELS[action] for action in permissions.ACTIONS
    ) + " |"
    separator = "| --- | " + " | ".join("---" for _ in permissions.ACTIONS) + " |"

    print(header)
    print(separator)
    cells = 0
    for role in permissions.ROLES:
        row = "| " + permissions.ROLE_LABELS[role] + " | "
        marks = []
        for action in permissions.ACTIONS:
            cells += 1
            marks.append("允许" if table[role][action] else "403")
        row += " | ".join(marks) + " |"
        print(row)

    allowed = sum(1 for role in permissions.ROLES for a in permissions.ACTIONS if table[role][a])
    print()
    print("MATRIX_CELLS=" + str(cells))
    print("ALLOWED=" + str(allowed) + " DENIED=" + str(cells - allowed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
