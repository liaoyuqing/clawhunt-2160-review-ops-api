"""调用方身份令牌的验签测试。

这一组用例守的是「身份不能被自报」：请求头里只有 actor_id 的明文写法、签名被改过、
签名对应的不是这个 actor、时间戳超出容差，都必须 401；而且错误响应里不能回显
期望签名或密钥。签名密钥一律从环境变量读，用例里没有硬编码的密钥字面量。
"""
from __future__ import annotations

import time

import pytest

from app.config import ConfigError, load_settings
from app.errors import InvalidActorTokenError
from app.identity import sign_actor_token, verify_actor_token
from tests.constants import ACTOR_EMPLOYEE, ACTOR_GATEWAY, ACTOR_SUPERVISOR
from tests.helpers import (
    CLOCK_TOLERANCE_ENV,
    SIGNING_KEY_ENV,
    actor_headers,
    clock_tolerance,
    plain_actor_header,
    signing_key,
    tampered_headers,
)

LIST_PATH = "/api/review/drafts"


def test_valid_token_is_accepted(client):
    response = client.get(LIST_PATH, headers=actor_headers(ACTOR_EMPLOYEE))
    assert response.status_code == 200
    assert response.json()["scope"]["site_id"]


def test_tampered_signature_is_401(client):
    response = client.get(LIST_PATH, headers=tampered_headers(ACTOR_EMPLOYEE))
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_ACTOR_TOKEN"


def test_signature_bound_to_another_actor_is_401(client):
    """拿员工的签名配上主管的 actor_id：签名与声明不匹配，必须 401。"""
    issued_at = int(time.time())
    signed_for_employee = sign_actor_token(ACTOR_EMPLOYEE, issued_at, signing_key())
    _actor, ts, signature = signed_for_employee.split(".")
    forged = ".".join((ACTOR_SUPERVISOR, ts, signature))
    response = client.get(LIST_PATH, headers={"X-Review-Actor": forged})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_ACTOR_TOKEN"


def test_expired_token_is_401(client):
    stale = int(time.time()) - clock_tolerance() - 60
    response = client.get(LIST_PATH, headers=actor_headers(ACTOR_EMPLOYEE, ts=stale))
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "ACTOR_TOKEN_EXPIRED"


def test_future_token_beyond_tolerance_is_401(client):
    ahead = int(time.time()) + clock_tolerance() + 60
    response = client.get(LIST_PATH, headers=actor_headers(ACTOR_EMPLOYEE, ts=ahead))
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "ACTOR_TOKEN_EXPIRED"


def test_plain_actor_header_is_401(client):
    """旧式明文头（只有 actor_id）不得被当成有效身份，更不得回退成匿名放行。"""
    response = client.get(LIST_PATH, headers=plain_actor_header(ACTOR_EMPLOYEE))
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_ACTOR_TOKEN"


def test_malformed_token_is_401(client):
    for token in ("", "not-a-token", ACTOR_EMPLOYEE + ".abc.signature"):
        response = client.get(LIST_PATH, headers={"X-Review-Actor": token})
        assert response.status_code == 401
        assert response.json()["error"]["code"] in {
            "UNAUTHENTICATED",
            "INVALID_ACTOR_TOKEN",
        }


def test_validly_signed_unknown_actor_is_401(client):
    """签名有效只证明「声明是密钥持有者签的」，不证明这个身份在册。"""
    response = client.get(LIST_PATH, headers=actor_headers(ACTOR_GATEWAY[:-1] + "9"))
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"


def test_error_body_does_not_echo_signature_or_key(client):
    headers = tampered_headers(ACTOR_EMPLOYEE)
    response = client.get(LIST_PATH, headers=headers)
    assert response.status_code == 401
    body = response.text
    presented_signature = headers["X-Review-Actor"].rsplit(".", 1)[1]
    expected = sign_actor_token(
        ACTOR_EMPLOYEE,
        int(headers["X-Review-Actor"].split(".")[1]),
        signing_key(),
    ).rsplit(".", 1)[1]
    assert presented_signature not in body
    assert expected not in body
    assert signing_key() not in body


def test_verify_rejects_token_signed_with_another_key():
    """换一把密钥签出来的令牌同样不通过，说明校验真的用了传进来的密钥。

    这里两把密钥都是本用例的局部字面量，只用于证明「签名与密钥绑定」，
    因此本用例不读环境变量、不需要数据库，可在离线子集里单独跑。
    """
    signed_with = "a" * 40
    verified_with = "b" * 40
    with pytest.raises(InvalidActorTokenError) as excinfo:
        verify_actor_token(
            sign_actor_token(ACTOR_EMPLOYEE, int(time.time()), signed_with),
            signing_key=verified_with,
            tolerance_seconds=30,
        )
    assert excinfo.value.code == "INVALID_ACTOR_TOKEN"


def test_missing_or_short_signing_key_raises_config_error():
    base_env = {
        "DATABASE_URL": "postgresql+psycopg://svc@db-host:5432/appdb",
        "REVIEW_IAM_MODE": "stub",
        "REVIEW_IAM_STUB_FILE": "fixtures/iam_stub.json",
        "REVIEW_CONTENT_SCHEMA_FILE": "fixtures/content_schema.json",
        "REVIEW_PAGE_SIZE": "20",
        "REVIEW_MAX_PAGE_SIZE": "100",
        CLOCK_TOLERANCE_ENV: "30",
    }
    with pytest.raises(ConfigError):
        load_settings(base_env)
    with pytest.raises(ConfigError):
        load_settings(dict(base_env, **{SIGNING_KEY_ENV: "k" * 31}))