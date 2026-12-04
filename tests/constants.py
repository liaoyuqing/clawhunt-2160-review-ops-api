"""测试共享的虚构数据（与 fixtures/iam_stub.json 对应）。"""
from __future__ import annotations

import uuid

ORG_ID = uuid.UUID("8c1f0a33-2b6d-4f77-9a05-5d6e7f8a9b01")
SITE_ID = uuid.UUID("1e2d3c4b-5a69-4878-9901-23456789abcd")
OTHER_SITE_ID = uuid.UUID("9b8a7c6d-5e4f-4321-8765-fedcba987654")

ACTOR_EMPLOYEE = "3f1c9a20-7d41-4c88-9b02-1a2b3c4d5e01"
ACTOR_SUPERVISOR = "3f1c9a20-7d41-4c88-9b02-1a2b3c4d5e02"
ACTOR_GATEWAY = "3f1c9a20-7d41-4c88-9b02-1a2b3c4d5e03"
ACTOR_OTHER_SITE = "3f1c9a20-7d41-4c88-9b02-1a2b3c4d5e04"

ACTOR_EMPLOYEE_UUID = uuid.UUID(ACTOR_EMPLOYEE)

DEFAULT_CONTENT = {
    "title": "会员空间复核草稿样例",
    "summary": "用于验证复核接口的虚构样例内容。",
    "tags": ["复核", "样例"],
    "sop_steps": ["核对字段", "提交审批"],
    "sla_minutes": 120,
}
