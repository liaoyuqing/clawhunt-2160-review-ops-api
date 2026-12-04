# 02 数据库迁移（四步往返）

前置：PostgreSQL 16.16（pgvector 0.8.7）已就绪，DATABASE_URL 指向独立测试库
clawhunt2160_test。连接串由 migrations/env.py 从环境变量读取，alembic.ini 里
sqlalchemy.url 留空，仓库内不存在任何隐式默认连接。

工作目录（cwd）：仓库根目录。

命令与输出：

| 步骤 | 命令 | exit_code | 真实末行 |
| --- | --- | --- | --- |
| 1 | python -m alembic current | 0 | 0001_initial (head) |
| 2 | python -m alembic downgrade -1 | 0 | （无额外输出，降级完成） |
| 3 | python -m alembic upgrade head | 0 | （无额外输出，升回 head） |
| 4 | python -m alembic check | 0 | No new upgrade operations detected. |

原始输出（PowerShell，已过滤 alembic 自身的 INFO 行）：

    --- current (exit=0)
        0001_initial (head)
    --- downgrade -1 (exit=0)
    --- upgrade head (exit=0)
    --- check (exit=0)
        No new upgrade operations detected.

说明：

- 第 2 步把两张业务表连同 5 个索引一起 drop，第 3 步重新建好，说明 downgrade
  与 upgrade 是对称的、可往返的，不是只能往前的单向脚本。
- 第 4 步 alembic check 把 models 的 metadata 与库中实际结构比对，输出
  No new upgrade operations detected. 说明迁移脚本没有漏字段、没有和模型漂移。
- 迁移脚本：migrations/versions/0001_initial_schema.py，建 review_draft 与
  review_draft_action 两张表，索引为 (org_id, site_id, status)、
  (org_id, site_id, created_by)、(org_id, site_id, feature_code) 与动作表的
  (draft_id, created_at)、(org_id, site_id)。
- 业务表统一字段：id(UUID)、org_id、site_id、created_at、created_by、
  updated_at、deleted_at；动作表另有 actor_id、actor_role、from_status、
  to_status、lock_version_before、lock_version_after 留痕字段。
