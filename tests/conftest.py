"""pytest 共享夹具。

环境变量由运行测试的进程注入（证据命令见 docs/checks/）。缺失时直接失败，
不提供任何代码内默认值，与 app.config 的规则保持一致。
"""
from __future__ import annotations

import os
import pathlib
import uuid

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent

REQUIRED = (
    "DATABASE_URL",
    "REVIEW_IAM_MODE",
    "REVIEW_IAM_STUB_FILE",
    "REVIEW_CONTENT_SCHEMA_FILE",
    "REVIEW_PAGE_SIZE",
    "REVIEW_MAX_PAGE_SIZE",
    "REVIEW_ACTOR_SIGNING_KEY",
    "REVIEW_ACTOR_CLOCK_TOLERANCE_SECONDS",
)

from tests.constants import (  # noqa: F401  (夹具消费方需要这些常量)
    ACTOR_EMPLOYEE,
    ACTOR_GATEWAY,
    ACTOR_OTHER_SITE,
    ACTOR_SUPERVISOR,
    DEFAULT_CONTENT,
    OTHER_SITE_ID,
    ORG_ID,
    SITE_ID,
)


#: 一旦用例请求这些夹具，就意味着要连真实 PostgreSQL 并读八个环境变量。
DB_FIXTURES = frozenset({"settings", "engine", "app", "client", "db", "make_draft"})


def pytest_collection_modifyitems(config, items):
    """给需要数据库的用例自动打 db 标记，离线子集用 -m "not db" 排除它们。"""
    for item in items:
        if DB_FIXTURES.intersection(getattr(item, "fixturenames", ())):
            item.add_marker(pytest.mark.db)


def pytest_addoption(parser):
    parser.addoption(
        "--offline",
        action="store_true",
        default=False,
        help="只跑不依赖数据库与外部配置的纯逻辑用例：不读环境变量，也不连库",
    )


def pytest_configure(config):
    if config.getoption("--offline"):
        return
    missing = [name for name in REQUIRED if not (os.environ.get(name) or "").strip()]
    if missing:
        raise pytest.UsageError("测试需要以下环境变量: " + ", ".join(missing))


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    """在测试输出末行打印权限矩阵格数，供核对。"""
    session = getattr(terminalreporter, "_session", None)
    if session is None:
        return
    marked = {item.nodeid for item in session.items if item.get_closest_marker("matrix_cell")}
    if not marked:
        return
    passed = {report.nodeid for report in terminalreporter.stats.get("passed", [])}
    terminalreporter.write_line(
        "MATRIX_CELLS=" + str(len(marked)) + " PASSED=" + str(len(marked & passed))
    )


@pytest.fixture(scope="session")
def settings():
    from app.config import load_settings

    return load_settings()


@pytest.fixture(scope="session")
def engine(settings):
    from app.db import build_engine

    eng = build_engine(settings.database_url)
    yield eng
    eng.dispose()


@pytest.fixture(scope="session", autouse=True)
def migrated(request):
    """全量用例前跑一次迁移；--offline 下完全不触碰数据库。"""
    if request.config.getoption("--offline"):
        yield
        return

    from alembic import command
    from alembic.config import Config

    request.getfixturevalue("engine")
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "migrations"))
    command.upgrade(cfg, "head")
    yield


@pytest.fixture(autouse=True)
def clean_db(request):
    """每个用例开始前清空业务表，避免用例之间互相污染；--offline 下跳过。"""
    if request.config.getoption("--offline"):
        yield
        return

    from sqlalchemy import text

    engine = request.getfixturevalue("engine")
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE review_draft_action, review_draft CASCADE"))
    yield


@pytest.fixture(scope="session")
def app(settings):
    from app.main import create_app

    return create_app(settings)


@pytest.fixture(scope="session")
def client(app):
    from fastapi.testclient import TestClient

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def db(engine):
    from app.db import build_session_factory

    factory = build_session_factory(engine)
    session = factory()
    yield session
    session.rollback()
    session.close()


@pytest.fixture()
def make_draft(db):
    from app.models import ReviewDraft

    def _make(
        *,
        org_id=ORG_ID,
        site_id=SITE_ID,
        status="draft",
        content=None,
        ai_content=None,
        created_by=None,
        level="L2",
        feature_code="F-001",
        lock_version=1,
    ):
        payload = dict(DEFAULT_CONTENT if content is None else content)
        actor = created_by or uuid.uuid4()
        draft = ReviewDraft(
            id=uuid.uuid4(),
            org_id=org_id,
            site_id=site_id,
            title=payload.get("title", "样例草稿"),
            feature_code=feature_code,
            level=level,
            status=status,
            ai_content=dict(DEFAULT_CONTENT if ai_content is None else ai_content),
            current_content=payload,
            lock_version=lock_version,
            created_by=actor,
            updated_by=actor,
        )
        db.add(draft)
        db.commit()
        db.refresh(draft)
        return draft

    return _make


@pytest.fixture()
def headers():
    """统一的请求头构造：用例只说「谁」，签名与时间戳由 tests.helpers 负责。"""
    from tests.helpers import actor_headers

    def _headers(actor_id: str) -> dict[str, str]:
        return actor_headers(actor_id)

    return _headers