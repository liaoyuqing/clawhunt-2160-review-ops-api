"""S2-IAM 接口桩。

真实身份、角色与数据范围由 S2-IAM 工单提供；本工单先用接口桩把调用面固定下来，
后续换成真实 HTTP 调用时只需要替换 StubIdentityService 的实现，调用方
app.deps 不变。桩目录文件由环境变量 REVIEW_IAM_STUB_FILE 指定，缺失即
app.config.ConfigError。

这个文件只提供 org / site / roles 这类「数据域与角色」信息，**不参与验签**。
调用方是不是本人由 app.identity 的 HMAC 令牌单独判定，因此读到或改到桩文件
并不能造出一个未签名的有效身份。

桩文件结构（JSON）形如：
    {"users": [{"actor_id": "...", "display_name": "...", "org_id": "...",
                "site_id": "...", "roles": ["employee"]}]}

全部为虚构数据，不含任何真实个人或企业信息。
"""
from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from app.errors import UnauthenticatedError


@dataclass(frozen=True)
class Principal:
    """调用方身份：包含数据域（org + site）与角色集合。"""

    actor_id: uuid.UUID
    display_name: str
    org_id: uuid.UUID
    site_id: uuid.UUID
    roles: frozenset[str] = field(default_factory=frozenset)

    @property
    def is_gateway_admin(self) -> bool:
        return "gateway_admin" in self.roles

    def has_role(self, role: str) -> bool:
        return role in self.roles


class StubIdentityService:
    """从桩目录文件读取身份、角色与数据范围。"""

    def __init__(self, stub_file: Path) -> None:
        self._stub_file = Path(stub_file)
        self._users: dict[str, dict] = {}
        self._load()

    def _load(self) -> None:
        raw = self._stub_file.read_text(encoding="utf-8")
        payload = json.loads(raw)
        users = payload.get("users")
        if not isinstance(users, list):
            raise ValueError("桩目录文件缺少 users 数组")
        for entry in users:
            actor_key = str(entry["actor_id"])
            self._users[actor_key] = entry

    def resolve(self, actor_key: str) -> Principal:
        """按调用方标识解析身份；未知或字段不全时抛 401。"""
        entry = self._users.get(actor_key)
        if entry is None:
            raise UnauthenticatedError(
                "桩目录中不存在该调用方身份",
                {"actor_id": actor_key},
            )
        try:
            actor_id = uuid.UUID(str(entry["actor_id"]))
            org_id = uuid.UUID(str(entry["org_id"]))
            site_id = uuid.UUID(str(entry["site_id"]))
        except (KeyError, ValueError) as exc:
            raise UnauthenticatedError(
                "桩目录中的身份数据不完整",
                {"actor_id": actor_key},
            ) from exc
        roles_raw = entry.get("roles") or []
        if not isinstance(roles_raw, list) or not roles_raw:
            raise UnauthenticatedError(
                "桩目录中的身份缺少角色",
                {"actor_id": actor_key},
            )
        return Principal(
            actor_id=actor_id,
            display_name=str(entry.get("display_name", actor_id)),
            org_id=org_id,
            site_id=site_id,
            roles=frozenset(str(role) for role in roles_raw),
        )

    def list_actors(self) -> list[str]:
        """列出桩目录里全部调用方标识，供测试与文档核对。"""
        return sorted(self._users)
