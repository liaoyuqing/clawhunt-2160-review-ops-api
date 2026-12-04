"""配置规则测试：只从环境变量读取、缺失即 ConfigError、不设默认值。"""
from __future__ import annotations

import pytest

from app.config import REQUIRED_ENV_VARS, ConfigError, load_settings

VALID_ENV = {
    "DATABASE_URL": "postgresql+psycopg://svc:secret@db-host:5432/appdb",
    "REVIEW_IAM_MODE": "stub",
    "REVIEW_IAM_STUB_FILE": "fixtures/iam_stub.json",
    "REVIEW_CONTENT_SCHEMA_FILE": "fixtures/content_schema.json",
    "REVIEW_PAGE_SIZE": "20",
    "REVIEW_MAX_PAGE_SIZE": "100",
}


def test_all_required_vars_are_declared():
    assert set(REQUIRED_ENV_VARS) == set(VALID_ENV)


@pytest.mark.parametrize("name", sorted(VALID_ENV))
def test_missing_env_var_raises_config_error(name):
    env = dict(VALID_ENV)
    env.pop(name)
    with pytest.raises(ConfigError):
        load_settings(env)


def test_blank_env_var_raises_config_error():
    env = dict(VALID_ENV)
    env["REVIEW_PAGE_SIZE"] = "   "
    with pytest.raises(ConfigError):
        load_settings(env)


def test_no_default_values_are_used():
    with pytest.raises(ConfigError):
        load_settings({})


def test_non_integer_page_size_raises():
    env = dict(VALID_ENV)
    env["REVIEW_PAGE_SIZE"] = "twenty"
    with pytest.raises(ConfigError):
        load_settings(env)


def test_page_size_must_not_exceed_max():
    env = dict(VALID_ENV)
    env["REVIEW_PAGE_SIZE"] = "500"
    env["REVIEW_MAX_PAGE_SIZE"] = "100"
    with pytest.raises(ConfigError):
        load_settings(env)


def test_unsupported_iam_mode_raises():
    env = dict(VALID_ENV)
    env["REVIEW_IAM_MODE"] = "live"
    with pytest.raises(ConfigError):
        load_settings(env)


def test_missing_stub_file_raises():
    env = dict(VALID_ENV)
    env["REVIEW_IAM_STUB_FILE"] = "fixtures/does_not_exist.json"
    with pytest.raises(ConfigError):
        load_settings(env)


def test_valid_env_parses():
    settings = load_settings(VALID_ENV)
    assert settings.page_size == 20
    assert settings.max_page_size == 100
    assert settings.database_url == VALID_ENV["DATABASE_URL"]
