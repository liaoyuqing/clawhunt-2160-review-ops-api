# 02 数据库迁移

前置：PostgreSQL 16 已就绪，DATABASE_URL 指向独立测试库 clawhunt2160_test。

命令：

    alembic upgrade head
    alembic current

输出（末行）：

    0001_initial (head)

退出码：0

说明：迁移脚本 migrations/versions/0001_initial_schema.py 建 review_draft 与
review_draft_action 两张表及 5 个索引。连接串由 migrations/env.py 从环境变量
DATABASE_URL 读取，alembic.ini 里 sqlalchemy.url 留空，不存在隐式默认连接。
