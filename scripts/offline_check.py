"""离线自检：不连数据库、不读环境变量，只用标准库断言四条交付契约。

运行：python scripts/offline_check.py
末行固定为 OFFLINE CHECK: PASS；任一断言失败则打印 OFFLINE CHECK: FAIL 并以 1 退出。
"""
from __future__ import annotations

import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import identity, permissions, state  # noqa: E402
from app.config import REQUIRED_ENV_VARS, ConfigError, load_settings  # noqa: E402
from app.errors import ActorTokenExpiredError, InvalidActorTokenError  # noqa: E402

FAILURES: list[str] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    if not ok:
        FAILURES.append(label + (": " + detail if detail else ""))
        print("  FAIL " + label + (": " + detail if detail else ""))


def section(name: str, summary: str) -> None:
    print(name + ": " + summary + (" ... OK" if not FAILURES else " ... 见下"))


def check_state_machine() -> None:
    legal = [
        (source, action)
        for action, (sources, _target) in state.TRANSITIONS.items()
        for source in sources
    ]
    illegal = [
        ("draft", state.ACTION_APPROVE),
        ("pending_review", state.ACTION_APPROVE),
        ("approved", state.ACTION_WITHDRAW),
        ("rejected", state.ACTION_CONFIRM),
        ("withdrawn", state.ACTION_ADOPT),
        ("draft", state.ACTION_RETURN),
        ("draft", state.ACTION_REJECT),
    ]
    for source, action in legal:
        check("legal " + source + "+" + action, state.can_transition(source, action))
        check("target " + action, state.target_status(action) is not None)
    for source, action in illegal:
        check("illegal " + source + "+" + action, not state.can_transition(source, action))
    section("[1/4] state machine", str(len(state.ACTION_NAMES)) + " actions, "
            + str(len(legal)) + " legal, " + str(len(illegal)) + " illegal")


def check_matrix() -> None:
    expected = {
        "employee": {"confirm": True, "submit_for_approval": True, "approve": False,
                     "return": False, "reject": False, "withdraw": True, "adopt": False},
        "supervisor": {"confirm": True, "submit_for_approval": True, "approve": True,
                       "return": True, "reject": True, "withdraw": False, "adopt": True},
        "gateway_admin": {"confirm": True, "submit_for_approval": True, "approve": True,
                          "return": True, "reject": True, "withdraw": True, "adopt": True},
    }
    cells = permissions.MATRIX_CELL_COUNT
    check("cells=28", cells == 28)
    check("matrix matches signed-off table", permissions.matrix() == expected)
    cross_site_ok = all(
        permissions.expected_status(permissions.ROLE_OTHER_SITE, action)
        == permissions.STATUS_NOT_FOUND
        for action in permissions.ACTIONS
    )
    check("other-site row expects 404", cross_site_ok)
    allowed = sum(
        1 for _, _, status in permissions.matrix_cells()
        if status == permissions.STATUS_ALLOWED
    )
    denied = sum(
        1 for _, _, status in permissions.matrix_cells()
        if status == permissions.STATUS_FORBIDDEN
    )
    not_found = sum(
        1 for _, _, status in permissions.matrix_cells()
        if status == permissions.STATUS_NOT_FOUND
    )
    section("[2/4] permission matrix", str(cells) + " cells (allow "
            + str(allowed) + " / deny " + str(denied) + " / not_found "
            + str(not_found) + ")")


def check_config() -> None:
    base = {
        "DATABASE_URL": "postgresql+psycopg://svc@db/appdb",
        "REVIEW_IAM_MODE": "stub",
        "REVIEW_IAM_STUB_FILE": str(ROOT / "fixtures" / "iam_stub.json"),
        "REVIEW_CONTENT_SCHEMA_FILE": str(ROOT / "fixtures" / "content_schema.json"),
        "REVIEW_PAGE_SIZE": "20",
        "REVIEW_MAX_PAGE_SIZE": "100",
        "REVIEW_ACTOR_SIGNING_KEY": "offline-check-signing-key-32-chars",
        "REVIEW_ACTOR_CLOCK_TOLERANCE_SECONDS": "30",
    }
    check("all 8 present -> Settings", load_settings(base).page_size == 20)
    for name in REQUIRED_ENV_VARS:
        reduced = {key: value for key, value in base.items() if key != name}
        try:
            load_settings(reduced)
        except ConfigError:
            continue
        check("missing " + name + " -> ConfigError", False)
    section("[3/4] config guard", str(len(REQUIRED_ENV_VARS)) + " required vars, missing -> ConfigError")


def check_actor_token() -> None:
    key = "offline-check-signing-key-32-chars"
    now = int(time.time())
    good = identity.sign_actor_token("8f1c2a44-0e5b-4c1e-9a7d-3b2f5c6d7e80", now, key)
    actor = identity.verify_actor_token(good, signing_key=key, tolerance_seconds=30, now=now)
    check("valid token accepted", actor.issued_at == now)
    parts = good.split(".")
    forged = ".".join((parts[0], parts[1], "0" * 64))
    try:
        identity.verify_actor_token(forged, signing_key=key, tolerance_seconds=30, now=now)
        check("tampered signature rejected", False)
    except InvalidActorTokenError:
        pass
    stale = identity.sign_actor_token("8f1c2a44-0e5b-4c1e-9a7d-3b2f5c6d7e80", now - 3600, key)
    try:
        identity.verify_actor_token(stale, signing_key=key, tolerance_seconds=30, now=now)
        check("expired token rejected", False)
    except ActorTokenExpiredError:
        pass
    section("[4/4] actor token", "tampered signature and expired token both rejected")


def main() -> int:
    check_state_machine()
    check_matrix()
    check_config()
    check_actor_token()
    if FAILURES:
        print("OFFLINE CHECK: FAIL")
        return 1
    print("OFFLINE CHECK: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
