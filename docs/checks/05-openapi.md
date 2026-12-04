# 05 OpenAPI 文档

命令：

    python -m scripts.dump_openapi

输出：

    OPENAPI_PATHS=11
      GET /api/review/drafts
      GET /api/review/drafts/{draft_id}
      POST /api/review/drafts/{draft_id}/adopt
      POST /api/review/drafts/{draft_id}/approve
      POST /api/review/drafts/{draft_id}/confirm
      PATCH /api/review/drafts/{draft_id}/content
      POST /api/review/drafts/{draft_id}/reject
      POST /api/review/drafts/{draft_id}/return
      POST /api/review/drafts/{draft_id}/submit-for-approval
      POST /api/review/drafts/{draft_id}/withdraw
      GET /healthz
    OPENAPI_WRITTEN=openapi.json

末行：OPENAPI_WRITTEN=openapi.json
退出码：0

说明：七个动作各注册为独立路由（不是通配路径），所以 OpenAPI 里每个动作都有
条目，审核方可逐动作核对权限矩阵。产物写入 docs/openapi.json。
