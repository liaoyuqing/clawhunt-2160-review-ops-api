"""复核接口的端到端测试，覆盖验收标准 2、3、4 与完整状态机。"""
from __future__ import annotations

import uuid

from app import state
from tests.constants import (
    ACTOR_EMPLOYEE,
    ACTOR_EMPLOYEE_UUID,
    ACTOR_GATEWAY,
    ACTOR_OTHER_SITE,
    ACTOR_SUPERVISOR,
    OTHER_SITE_ID,
)

VALID_CONTENT = {
    "title": "会员空间复核草稿样例",
    "summary": "用于验证复核接口的虚构样例内容。",
    "tags": ["复核", "样例"],
    "sop_steps": ["核对字段", "提交审批"],
    "sla_minutes": 120,
}


def test_healthz(client, headers):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_unknown_actor_is_unauthenticated(client):
    response = client.get("/api/review/drafts")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"


def test_list_is_scoped_to_org_and_site(client, headers, make_draft):
    own = make_draft(status=state.STATUS_PENDING_REVIEW, created_by=uuid.uuid4())
    make_draft(
        status=state.STATUS_PENDING_REVIEW,
        site_id=OTHER_SITE_ID,
        created_by=uuid.uuid4(),
    )
    response = client.get(
        "/api/review/drafts",
        params={"status": "pending_review", "page": 1},
        headers=headers(ACTOR_EMPLOYEE),
    )
    assert response.status_code == 200
    body = response.json()
    assert [item["id"] for item in body["items"]] == [str(own.id)]
    assert body["scope"]["org_id"] == str(own.org_id)
    assert body["scope"]["site_id"] == str(own.site_id)


def test_list_filters_and_boxes(client, headers, make_draft):
    to_review = make_draft(
        status=state.STATUS_PENDING_REVIEW, feature_code="F-A", created_by=uuid.uuid4()
    )
    to_approve = make_draft(
        status=state.STATUS_PENDING_APPROVAL,
        feature_code="F-A",
        created_by=ACTOR_EMPLOYEE_UUID,
    )

    by_box_review = client.get(
        "/api/review/drafts", params={"box": "to_review"}, headers=headers(ACTOR_EMPLOYEE)
    ).json()
    assert [item["id"] for item in by_box_review["items"]] == [str(to_review.id)]

    by_box_approve = client.get(
        "/api/review/drafts", params={"box": "to_approve"}, headers=headers(ACTOR_SUPERVISOR)
    ).json()
    assert [item["id"] for item in by_box_approve["items"]] == [str(to_approve.id)]

    by_feature = client.get(
        "/api/review/drafts",
        params={"feature_code": "F-A"},
        headers=headers(ACTOR_SUPERVISOR),
    ).json()
    assert {item["id"] for item in by_feature["items"]} == {
        str(to_review.id),
        str(to_approve.id),
    }

    by_level = client.get(
        "/api/review/drafts",
        params={"level": "L9"},
        headers=headers(ACTOR_SUPERVISOR),
    ).json()
    assert by_level["total"] == 0

    drafted_by_me = client.get(
        "/api/review/drafts",
        params={"box": "drafted_by_me"},
        headers=headers(ACTOR_EMPLOYEE),
    ).json()
    assert [item["id"] for item in drafted_by_me["items"]] == [str(to_approve.id)]


def test_detail_contains_content_diff_and_timeline(client, headers, make_draft):
    ai = dict(VALID_CONTENT, sla_minutes=30, summary="AI 生成的摘要内容。")
    draft = make_draft(
        ai_content=ai,
        content=VALID_CONTENT,
        status=state.STATUS_PENDING_REVIEW,
        created_by=uuid.uuid4(),
    )
    response = client.get(
        f"/api/review/drafts/{draft.id}", headers=headers(ACTOR_EMPLOYEE)
    )
    assert response.status_code == 200
    body = response.json()
    assert body["ai_content"] == ai
    assert body["current_content"] == VALID_CONTENT
    by_field = {row["field"]: row for row in body["diff"]}
    assert by_field["sla_minutes"]["changed"] is True
    assert by_field["title"]["changed"] is False
    assert body["timeline"] == []


def test_acceptance_2_other_site_employee_gets_404(client, headers, make_draft):
    """验收标准 2：其他 site 员工读取草稿详情返回 404。"""
    draft = make_draft(status=state.STATUS_PENDING_REVIEW, created_by=uuid.uuid4())
    response = client.get(
        f"/api/review/drafts/{draft.id}", headers=headers(ACTOR_OTHER_SITE)
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_acceptance_2_other_site_action_also_404(client, headers, make_draft):
    draft = make_draft(status=state.STATUS_PENDING_REVIEW, created_by=uuid.uuid4())
    response = client.post(
        f"/api/review/drafts/{draft.id}/confirm",
        json={"lock_version": draft.lock_version},
        headers=headers(ACTOR_OTHER_SITE),
    )
    assert response.status_code == 404


def test_acceptance_3_patch_in_pending_approval_is_409(client, headers, make_draft):
    """验收标准 3：pending_approval 状态下 PATCH 内容返回 409。"""
    draft = make_draft(status=state.STATUS_PENDING_APPROVAL, created_by=uuid.uuid4())
    response = client.patch(
        f"/api/review/drafts/{draft.id}/content",
        json={"lock_version": draft.lock_version, "content": VALID_CONTENT},
        headers=headers(ACTOR_SUPERVISOR),
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "INVALID_STATE"


def test_acceptance_4_stale_lock_version_is_409(client, headers, make_draft):
    """验收标准 4：携带过期 lock_version 的 approve 返回 409 VERSION_CONFLICT。"""
    draft = make_draft(status=state.STATUS_PENDING_APPROVAL, created_by=uuid.uuid4())
    response = client.post(
        f"/api/review/drafts/{draft.id}/approve",
        json={"lock_version": draft.lock_version + 7, "comment": "过期版本"},
        headers=headers(ACTOR_SUPERVISOR),
    )
    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "VERSION_CONFLICT"
    assert error["detail"]["expected_lock_version"] == draft.lock_version


def test_patch_content_in_pending_review_updates_and_validates(
    client, headers, make_draft
):
    draft = make_draft(status=state.STATUS_PENDING_REVIEW, created_by=uuid.uuid4())
    updated = dict(VALID_CONTENT, sla_minutes=45)
    response = client.patch(
        f"/api/review/drafts/{draft.id}/content",
        json={"lock_version": draft.lock_version, "content": updated},
        headers=headers(ACTOR_SUPERVISOR),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["current_content"] == updated
    assert body["lock_version"] == draft.lock_version + 1
    assert body["timeline"][0]["action"] == "patch_content"
    assert body["timeline"][0]["lock_version_after"] == draft.lock_version + 1


def test_patch_content_schema_failure_is_422(client, headers, make_draft):
    draft = make_draft(status=state.STATUS_PENDING_REVIEW, created_by=uuid.uuid4())
    broken = dict(VALID_CONTENT)
    broken["sla_minutes"] = 1
    broken["title"] = ""
    response = client.patch(
        f"/api/review/drafts/{draft.id}/content",
        json={"lock_version": draft.lock_version, "content": broken},
        headers=headers(ACTOR_SUPERVISOR),
    )
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "CONTENT_SCHEMA_INVALID"
    assert error["detail"]["errors"]


def test_patch_content_requires_valid_lock_version(client, headers, make_draft):
    draft = make_draft(status=state.STATUS_PENDING_REVIEW, created_by=uuid.uuid4())
    response = client.patch(
        f"/api/review/drafts/{draft.id}/content",
        json={"lock_version": 999, "content": VALID_CONTENT},
        headers=headers(ACTOR_SUPERVISOR),
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "VERSION_CONFLICT"


def test_full_state_machine_lifecycle(client, headers, make_draft):
    draft = make_draft(status=state.STATUS_DRAFT, created_by=uuid.uuid4())

    step1 = client.post(
        f"/api/review/drafts/{draft.id}/confirm",
        json={"lock_version": 1},
        headers=headers(ACTOR_EMPLOYEE),
    )
    assert step1.status_code == 200
    assert step1.json()["status"] == state.STATUS_PENDING_REVIEW

    step2 = client.post(
        f"/api/review/drafts/{draft.id}/submit-for-approval",
        json={"lock_version": 2},
        headers=headers(ACTOR_EMPLOYEE),
    )
    assert step2.status_code == 200
    assert step2.json()["status"] == state.STATUS_PENDING_APPROVAL

    step3 = client.post(
        f"/api/review/drafts/{draft.id}/approve",
        json={"lock_version": 3, "comment": "同意"},
        headers=headers(ACTOR_SUPERVISOR),
    )
    assert step3.status_code == 200
    assert step3.json()["status"] == state.STATUS_APPROVED

    step4 = client.post(
        f"/api/review/drafts/{draft.id}/adopt",
        json={"lock_version": 4},
        headers=headers(ACTOR_SUPERVISOR),
    )
    assert step4.status_code == 200
    assert step4.json()["status"] == state.STATUS_ADOPTED

    detail = client.get(
        f"/api/review/drafts/{draft.id}", headers=headers(ACTOR_SUPERVISOR)
    ).json()
    actions = [item["action"] for item in detail["timeline"]]
    assert actions == [
        "confirm",
        "submit_for_approval",
        "approve",
        "adopt",
    ]
    assert [item["lock_version_after"] for item in detail["timeline"]] == [2, 3, 4, 5]


def test_concurrent_writers_only_one_wins(engine, make_draft):
    """两个会话同时持有同一版本号时，只有一个能推进状态。

    这不是「传错版本号」的构造用例，而是真实并发语义：两个 session 都读到
    lock_version=1，先提交的赢，后提交的条件更新命中 0 行，必须 409。
    """
    import pytest as _pytest

    from app.db import build_session_factory
    from app.errors import VersionConflictError
    from app.iam import Principal
    from app.models import ReviewDraft
    from app.services import review

    draft = make_draft(status=state.STATUS_PENDING_REVIEW, created_by=uuid.uuid4())
    factory = build_session_factory(engine)
    first, second = factory(), factory()
    try:
        principal = Principal(
            actor_id=uuid.uuid4(),
            display_name="并发用例",
            org_id=draft.org_id,
            site_id=draft.site_id,
            roles=frozenset({"supervisor"}),
        )

        a = first.get(ReviewDraft, draft.id)
        b = second.get(ReviewDraft, draft.id)
        assert a.lock_version == 1 and b.lock_version == 1

        review.perform_action(
            first, principal, a, state.ACTION_SUBMIT_FOR_APPROVAL, 1, "先到的请求"
        )
        first.commit()

        # 后到者此时内存里仍是 pending_review + lock_version=1：
        # 状态机同样放行 submit_for_approval，但条件更新命中 0 行，
        # 必须在写库处拦下，否则就是一次静默的丢失更新。
        with _pytest.raises(VersionConflictError):
            review.perform_action(
                second,
                principal,
                b,
                state.ACTION_SUBMIT_FOR_APPROVAL,
                1,
                "后到的请求",
            )
        second.rollback()

        second.expire_all()
        assert second.get(ReviewDraft, draft.id).lock_version == 2
        assert second.get(ReviewDraft, draft.id).status == state.STATUS_PENDING_APPROVAL
    finally:
        first.close()
        second.close()


def test_invalid_state_is_409(client, headers, make_draft):
    draft = make_draft(status=state.STATUS_DRAFT, created_by=uuid.uuid4())
    response = client.post(
        f"/api/review/drafts/{draft.id}/approve",
        json={"lock_version": 1},
        headers=headers(ACTOR_SUPERVISOR),
    )
    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "INVALID_STATE"
    assert error["detail"]["current_status"] == state.STATUS_DRAFT


def test_employee_cannot_approve(client, headers, make_draft):
    draft = make_draft(status=state.STATUS_PENDING_APPROVAL, created_by=uuid.uuid4())
    response = client.post(
        f"/api/review/drafts/{draft.id}/approve",
        json={"lock_version": 1},
        headers=headers(ACTOR_EMPLOYEE),
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_return_and_reject_branches(client, headers, make_draft):
    returned = make_draft(status=state.STATUS_PENDING_APPROVAL, created_by=uuid.uuid4())
    response = client.post(
        f"/api/review/drafts/{returned.id}/return",
        json={"lock_version": 1, "comment": "需补充"},
        headers=headers(ACTOR_SUPERVISOR),
    )
    assert response.status_code == 200
    assert response.json()["status"] == state.STATUS_RETURNED

    # returned 可以重新确认回到 pending_review。
    reconfirm = client.post(
        f"/api/review/drafts/{returned.id}/confirm",
        json={"lock_version": 2},
        headers=headers(ACTOR_EMPLOYEE),
    )
    assert reconfirm.status_code == 200
    assert reconfirm.json()["status"] == state.STATUS_PENDING_REVIEW

    rejected = make_draft(status=state.STATUS_PENDING_APPROVAL, created_by=uuid.uuid4())
    reject = client.post(
        f"/api/review/drafts/{rejected.id}/reject",
        json={"lock_version": 1, "comment": "不通过"},
        headers=headers(ACTOR_GATEWAY),
    )
    assert reject.status_code == 200
    assert reject.json()["status"] == state.STATUS_REJECTED


def test_withdraw_flow(client, headers, make_draft):
    draft = make_draft(status=state.STATUS_PENDING_APPROVAL, created_by=uuid.uuid4())
    response = client.post(
        f"/api/review/drafts/{draft.id}/withdraw",
        json={"lock_version": 1},
        headers=headers(ACTOR_GATEWAY),
    )
    assert response.status_code == 200
    assert response.json()["status"] == state.STATUS_WITHDRAWN


def test_unknown_action_path_is_404(client, headers, make_draft):
    draft = make_draft(status=state.STATUS_PENDING_REVIEW, created_by=uuid.uuid4())
    response = client.post(
        f"/api/review/drafts/{draft.id}/no-such-action",
        json={"lock_version": 1},
        headers=headers(ACTOR_SUPERVISOR),
    )
    assert response.status_code == 404


def test_openapi_schema_is_served(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    paths = schema["paths"]
    assert "/api/review/drafts" in paths
    assert "/api/review/drafts/{draft_id}/content" in paths
    for action in ("confirm", "submit-for-approval", "approve", "return", "reject", "withdraw", "adopt"):
        assert f"/api/review/drafts/{{draft_id}}/{action}" in paths