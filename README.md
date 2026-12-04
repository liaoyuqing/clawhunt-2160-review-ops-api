# 会员空间平台 · 复核操作接口（工单 2160）

面向员工的复核队列接口：草稿列表、详情、内容修改，以及七个状态机动作
（确认 / 提交审批 / 审批通过 / 退回 / 驳回 / 撤回 / 采纳）。所有写操作都带
lock_version 乐观锁，全部按 org + site 数据域隔离。

技术栈：Python 3.11、FastAPI 0.115、SQLAlchemy 2.0、Alembic 1.14、PostgreSQL 16。

## 1. 接口清单

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | /api/review/drafts | 列表，支持 status / level / feature_code / box / page |
| GET | /api/review/drafts/{id} | 详情，含 ai_content、current_content、字段级差异、动作时间线 |
| PATCH | /api/review/drafts/{id}/content | 修改内容，仅 pending_review |
| POST | /api/review/drafts/{id}/confirm | 确认 |
| POST | /api/review/drafts/{id}/submit-for-approval | 提交审批 |
| POST | /api/review/drafts/{id}/approve | 审批通过 |
| POST | /api/review/drafts/{id}/return | 退回 |
| POST | /api/review/drafts/{id}/reject | 驳回 |
| POST | /api/review/drafts/{id}/withdraw | 撤回 |
| POST | /api/review/drafts/{id}/adopt | 采纳 |

box 取值：to_review（待我复核，即 pending_review）、to_approve（待我审批，即
pending_approval）、drafted_by_me（我起草的）。

OpenAPI 文档：docs/openapi.json，由 scripts/dump_openapi.py 生成；服务启动后也可
在 /docs 查看交互式文档。

## 2. 状态机

    draft --confirm--> pending_review --submit_for_approval--> pending_approval
                                  |                                   |
                                  |                          approve --> approved --adopt--> adopted
                                  |                          return  --> returned --confirm--> pending_review
                                  |                          reject  --> rejected
                                  +--withdraw--> withdrawn   （pending_approval 同样可 withdraw）

每个动作在 app/state.py 的 TRANSITIONS 里显式声明「允许的源状态集合 + 目标状态」，
当前状态不允许该动作时返回 HTTP 409、错误码 INVALID_STATE。

## 3. 权限矩阵

矩阵是 3 个角色 × 7 个动作 = 21 格。下表由 scripts/render_matrix.py 从
app/permissions.py 渲染，文档与代码同源：

| 角色 \ 动作 | 确认 | 提交审批 | 审批通过 | 退回 | 驳回 | 撤回 | 采纳 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 普通员工 | 允许 | 允许 | 403 | 403 | 403 | 允许 | 403 |
| 主管 | 允许 | 允许 | 允许 | 允许 | 允许 | 403 | 允许 |
| 网关管理员 | 允许 | 允许 | 允许 | 允许 | 允许 | 允许 | 允许 |

21 格中 16 格允许、5 格拒绝。每一格都有独立测试，见
tests/test_permission_matrix.py；用例按 role-action 参数化，末行打印
MATRIX_CELLS / PASSED 供核对。

第四类身份「其他 site 的员工」不属于矩阵格：它撞的是数据域隔离，期望结果是
404 而不是 403，由 tests/test_api.py 的验收标准 2 用例覆盖。

## 4. 错误码

| 状态码 | code | 场景 |
| --- | --- | --- |
| 401 | UNAUTHENTICATED | 请求头缺失身份或桩目录里查不到 |
| 403 | FORBIDDEN | 角色无权执行该动作 |
| 404 | NOT_FOUND | 资源不存在，或不在本 org / 本 site 数据域内 |
| 409 | VERSION_CONFLICT | lock_version 与库中当前值不一致 |
| 409 | INVALID_STATE | 当前状态不允许该动作 |
| 422 | CONTENT_SCHEMA_INVALID | 修改后的内容未通过 schema 校验 |

所有非 2xx 响应统一信封：{"error": {"code": ..., "message": ..., "detail": {...}}}。

## 5. 配置（全部来自环境变量，无代码内默认值）

| 变量 | 说明 |
| --- | --- |
| DATABASE_URL | 数据库连接串，驱动为 postgresql+psycopg |
| REVIEW_IAM_MODE | 目前只接受 stub（S2-IAM 未上线） |
| REVIEW_IAM_STUB_FILE | 身份桩目录 JSON 路径 |
| REVIEW_CONTENT_SCHEMA_FILE | 内容 JSON Schema 路径 |
| REVIEW_PAGE_SIZE | 默认每页条数 |
| REVIEW_MAX_PAGE_SIZE | 每页条数上限 |

缺任何一项、或取值非法，app/config.py 都会抛 ConfigError 让进程启动失败，
不会带着猜测的默认值跑起来。

## 6. 依赖对接点（S2-IAM）

身份、角色与数据范围由 S2-IAM 工单提供，本单先用接口桩
app/iam.py 的 StubIdentityService：从 REVIEW_IAM_STUB_FILE 指向的 JSON 读取
actor_id / org_id / site_id / roles。换成真实服务时只需替换该类的 resolve 实现，
调用方 app/deps.py 的 get_principal 不变。

调用方身份通过请求头 X-Review-Actor 传入（真实环境下由网关注入并校验）。

## 7. 运行与测试

    pip install -r requirements-dev.txt
    alembic upgrade head
    python -m scripts.dump_openapi
    python -m pytest

启动服务：

    uvicorn app.main:app --host <监听地址> --port <端口>

测试需要 6 个环境变量（见第 5 节），缺失时 pytest 直接报 UsageError 并列出缺项，
不会静默跳过。

## 8. 测试结果

最近一次在本机 PostgreSQL 16 上全量运行：106 passed，末行
MATRIX_CELLS=21 PASSED=21。逐条命令与真实末行见 docs/checks/。
反向对照（改坏权限矩阵、去掉乐观锁条件更新）均为先变红、还原后变绿。

## 9. 数据

全部为虚构数据（fixtures/iam_stub.json 与测试里的样例内容），不含任何真实
个人信息或企业信息。
