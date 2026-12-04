"""初始 schema：复核草稿主表与动作时间线表。

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-04 10:20:00
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "review_draft",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("site_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("feature_code", sa.String(length=64), nullable=False),
        sa.Column("level", sa.String(length=8), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("ai_content", postgresql.JSONB(), nullable=False),
        sa.Column("current_content", postgresql.JSONB(), nullable=False),
        sa.Column("lock_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_review_draft_scope_status", "review_draft", ["org_id", "site_id", "status"])
    op.create_index("ix_review_draft_scope_created_by", "review_draft", ["org_id", "site_id", "created_by"])
    op.create_index("ix_review_draft_scope_feature", "review_draft", ["org_id", "site_id", "feature_code"])

    op.create_table(
        "review_draft_action",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("site_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("draft_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("action", sa.String(length=32), nullable=False),
        sa.Column("actor_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("actor_role", sa.String(length=32), nullable=False),
        sa.Column("from_status", sa.String(length=24), nullable=False),
        sa.Column("to_status", sa.String(length=24), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("lock_version_before", sa.Integer(), nullable=False),
        sa.Column("lock_version_after", sa.Integer(), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["draft_id"], ["review_draft.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_review_draft_action_draft", "review_draft_action", ["draft_id", "created_at"])
    op.create_index("ix_review_draft_action_scope", "review_draft_action", ["org_id", "site_id"])


def downgrade() -> None:
    op.drop_index("ix_review_draft_action_scope", table_name="review_draft_action")
    op.drop_index("ix_review_draft_action_draft", table_name="review_draft_action")
    op.drop_table("review_draft_action")
    op.drop_index("ix_review_draft_scope_feature", table_name="review_draft")
    op.drop_index("ix_review_draft_scope_created_by", table_name="review_draft")
    op.drop_index("ix_review_draft_scope_status", table_name="review_draft")
    op.drop_table("review_draft")
