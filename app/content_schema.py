"""草稿内容的 schema 校验。

内容 schema 用 JSON Schema（Draft 2020-12）表达，驱动为 jsonschema。
修改内容后按该 schema 重新校验，不合格返回 HTTP 422。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from app.errors import ContentSchemaError

SCHEMA_FILE = "content_schema.json"

# 相对包根目录的默认 schema 位置；运行时由调用方显式提供路径，避免隐式默认值。
DEFAULT_SCHEMA_PATH = Path(__file__).resolve().parent.parent / "fixtures" / SCHEMA_FILE


def load_schema(path: Path | None = None) -> dict[str, Any]:
    """读取 schema 定义。"""
    target = Path(path) if path is not None else DEFAULT_SCHEMA_PATH
    return json.loads(target.read_text(encoding="utf-8"))


def validate_content(payload: Any, schema: dict[str, Any]) -> None:
    """校验内容；不通过抛 ContentSchemaError（422）。"""
    validator = Draft202012Validator(schema)
    errors: list[dict[str, Any]] = []
    for error in sorted(validator.iter_errors(payload), key=lambda item: list(item.path)):
        json_path = "/" + "/".join(str(part) for part in error.path) if error.path else "/"
        errors.append(
            {
                "json_path": json_path,
                "message": error.message,
                "validator": error.validator,
            }
        )
    if errors:
        raise ContentSchemaError(errors)
