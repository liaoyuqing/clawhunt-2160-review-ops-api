"""证据脚本：验证配置缺失即失败、不设默认值。"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import ConfigError, load_settings

BASE_ENV = {
    "DATABASE_URL": "postgresql+psycopg://svc@db/appdb",
    "REVIEW_IAM_MODE": "stub",
    "REVIEW_IAM_STUB_FILE": "fixtures/iam_stub.json",
    "REVIEW_CONTENT_SCHEMA_FILE": "fixtures/content_schema.json",
    "REVIEW_PAGE_SIZE": "20",
    "REVIEW_MAX_PAGE_SIZE": "100",
    "REVIEW_ACTOR_SIGNING_KEY": "local-probe-signing-key-2160-not-a-secret",
    "REVIEW_ACTOR_CLOCK_TOLERANCE_SECONDS": "30",
}

CASES = [
    ("全部缺失", {}),
    ("仅缺 DATABASE_URL", {k: v for k, v in BASE_ENV.items() if k != "DATABASE_URL"}),
    ("page_size 非整数", dict(BASE_ENV, REVIEW_PAGE_SIZE="abc")),
    ("签名密钥过短", dict(BASE_ENV, REVIEW_ACTOR_SIGNING_KEY="k" * 31)),
    ("时钟容差越界", dict(BASE_ENV, REVIEW_ACTOR_CLOCK_TOLERANCE_SECONDS="301")),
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