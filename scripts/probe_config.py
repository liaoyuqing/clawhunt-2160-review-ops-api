"""证据脚本：验证配置缺失即失败、不设默认值。"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import ConfigError, load_settings

CASES = [
    ("全部缺失", {}),
    ("仅缺 DATABASE_URL", {
        "REVIEW_IAM_MODE": "stub",
        "REVIEW_IAM_STUB_FILE": "fixtures/iam_stub.json",
        "REVIEW_CONTENT_SCHEMA_FILE": "fixtures/content_schema.json",
        "REVIEW_PAGE_SIZE": "20",
        "REVIEW_MAX_PAGE_SIZE": "100",
    }),
    ("page_size 非整数", {
        "DATABASE_URL": "postgresql+psycopg://svc@db/appdb",
        "REVIEW_IAM_MODE": "stub",
        "REVIEW_IAM_STUB_FILE": "fixtures/iam_stub.json",
        "REVIEW_CONTENT_SCHEMA_FILE": "fixtures/content_schema.json",
        "REVIEW_PAGE_SIZE": "abc",
        "REVIEW_MAX_PAGE_SIZE": "100",
    }),
]


def main() -> int:
    failures = 0
    for name, env in CASES:
        try:
            load_settings(env)
        except ConfigError as exc:
            print("CASE " + name + " -> ConfigError: " + str(exc))
        else:
            failures += 1
            print("CASE " + name + " -> 未抛错（不符合约定）")
    print("CONFIG_CASES=" + str(len(CASES)) + " UNEXPECTED=" + str(failures))
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
