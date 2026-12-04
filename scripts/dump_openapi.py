"""导出 OpenAPI 文档到 docs/openapi.json。

配置从环境变量读取（与运行服务时一致），缺失即失败。
"""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def main() -> int:
    from app.config import load_settings
    from app.main import create_app

    settings = load_settings()
    app = create_app(settings)
    schema = app.openapi()

    target = ROOT / "docs" / "openapi.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(schema, ensure_ascii=False, indent=2), encoding="utf-8")

    paths = sorted(schema["paths"])
    print("OPENAPI_PATHS=" + str(len(paths)))
    for path in paths:
        methods = ",".join(sorted(m.upper() for m in schema["paths"][path]))
        print("  " + methods + " " + path)
    print("OPENAPI_WRITTEN=" + target.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
