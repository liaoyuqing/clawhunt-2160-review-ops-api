"""配置只从环境变量读取。

硬规则（交付约定）：
  * 任何配置项都没有代码内默认值；
  * 缺失或非法一律抛 :class:`ConfigError`，让进程启动失败，而不是带着猜测的配置跑起来。
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping


class ConfigError(RuntimeError):
    """配置缺失或不合法。"""


REQUIRED_ENV_VARS: tuple[str, ...] = (
    "DATABASE_URL",
    "REVIEW_IAM_MODE",
    "REVIEW_IAM_STUB_FILE",
    "REVIEW_CONTENT_SCHEMA_FILE",
    "REVIEW_PAGE_SIZE",
    "REVIEW_MAX_PAGE_SIZE",
    "REVIEW_ACTOR_SIGNING_KEY",
    "REVIEW_ACTOR_CLOCK_TOLERANCE_SECONDS",
)


MIN_SIGNING_KEY_LENGTH = 32
MAX_CLOCK_TOLERANCE_SECONDS = 300


@dataclass(frozen=True)
class Settings:
    """一次性解析后的运行配置（全部来自环境变量）。"""

    database_url: str
    iam_mode: str
    iam_stub_file: Path
    content_schema_file: Path
    page_size: int
    max_page_size: int
    actor_signing_key: str
    actor_clock_tolerance_seconds: int

    def describe(self) -> dict[str, str]:
        """给启动日志用的安全摘要：不包含任何连接串内容。"""
        return {
            "iam_mode": self.iam_mode,
            "iam_stub_file": self.iam_stub_file.name,
            "content_schema_file": self.content_schema_file.name,
            "page_size": str(self.page_size),
            "max_page_size": str(self.max_page_size),
            "actor_token": "hmac-sha256",
            "actor_clock_tolerance_seconds": str(self.actor_clock_tolerance_seconds),
        }


def _read_int(env: Mapping[str, str], name: str) -> int:
    raw = (env.get(name) or "").strip()
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"环境变量 {name} 必须是整数，收到 {raw!r}") from exc


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """从环境变量解析配置；缺一个都不行。

    :param env: 便于测试注入的环境映射；``None`` 表示读进程环境。
    :raises ConfigError: 变量缺失、为空、取值非法。
    """
    source: Mapping[str, str] = os.environ if env is None else env
    missing = [name for name in REQUIRED_ENV_VARS if not (source.get(name) or "").strip()]
    if missing:
        raise ConfigError("缺少必需环境变量: " + ", ".join(sorted(missing)))

    iam_mode = (source["REVIEW_IAM_MODE"] or "").strip()
    if iam_mode != "stub":
        raise ConfigError(
            f"REVIEW_IAM_MODE 当前只支持 stub（S2-IAM 尚未上线），收到 {iam_mode!r}"
        )

    stub_file = Path((source["REVIEW_IAM_STUB_FILE"] or "").strip())
    if not stub_file.is_file():
        raise ConfigError(f"REVIEW_IAM_STUB_FILE 指向的桩目录文件不存在: {stub_file}")

    schema_file = Path((source["REVIEW_CONTENT_SCHEMA_FILE"] or "").strip())
    if not schema_file.is_file():
        raise ConfigError(f"REVIEW_CONTENT_SCHEMA_FILE 指向的 schema 文件不存在: {schema_file}")

    page_size = _read_int(source, "REVIEW_PAGE_SIZE")
    max_page_size = _read_int(source, "REVIEW_MAX_PAGE_SIZE")
    if page_size < 1:
        raise ConfigError(f"REVIEW_PAGE_SIZE 必须 >= 1，收到 {page_size}")
    if max_page_size < 1:
        raise ConfigError(f"REVIEW_MAX_PAGE_SIZE 必须 >= 1，收到 {max_page_size}")
    if page_size > max_page_size:
        raise ConfigError(
            f"REVIEW_PAGE_SIZE({page_size}) 不能大于 REVIEW_MAX_PAGE_SIZE({max_page_size})"
        )

    # 签名密钥只从环境变量读；长度不足直接拒绝启动，而不是悄悄截断或补默认值。
    signing_key = (source["REVIEW_ACTOR_SIGNING_KEY"] or "").strip()
    if len(signing_key) < MIN_SIGNING_KEY_LENGTH:
        raise ConfigError(
            "REVIEW_ACTOR_SIGNING_KEY 长度必须 >= "
            + str(MIN_SIGNING_KEY_LENGTH)
            + " 个字符，当前 "
            + str(len(signing_key))
        )

    tolerance = _read_int(source, "REVIEW_ACTOR_CLOCK_TOLERANCE_SECONDS")
    if tolerance < 1 or tolerance > MAX_CLOCK_TOLERANCE_SECONDS:
        raise ConfigError(
            "REVIEW_ACTOR_CLOCK_TOLERANCE_SECONDS 必须在 1.."
            + str(MAX_CLOCK_TOLERANCE_SECONDS)
            + " 之间，收到 "
            + str(tolerance)
        )

    return Settings(
        database_url=(source["DATABASE_URL"] or "").strip(),
        iam_mode=iam_mode,
        iam_stub_file=stub_file,
        content_schema_file=schema_file,
        page_size=page_size,
        max_page_size=max_page_size,
        actor_signing_key=signing_key,
        actor_clock_tolerance_seconds=tolerance,
    )
