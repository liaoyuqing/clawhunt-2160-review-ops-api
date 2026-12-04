"""应用装配与统一异常处理。"""
from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.review import router as review_router
from app.config import ConfigError, Settings, load_settings
from app.db import build_engine, build_session_factory
from app.errors import ApiError
from app.iam import StubIdentityService


def _error_response(status_code: int, code: str, message: str, detail: dict | None) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "detail": detail or {}}},
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    """装配应用。配置缺省时从环境变量解析，缺失即抛 ConfigError。"""
    resolved = settings if settings is not None else load_settings()

    app = FastAPI(
        title="ClawHunt 2160 复核操作接口",
        version="1.0.0",
        description="会员空间平台复核草稿的状态机操作接口（技术栈：Python 3.11 + FastAPI + SQLAlchemy 2 + Alembic + PostgreSQL 16）。",
    )

    app.state.settings = resolved
    app.state.identity_service = StubIdentityService(resolved.iam_stub_file)
    app.state.engine = build_engine(resolved.database_url)
    app.state.session_factory = build_session_factory(app.state.engine)

    @app.exception_handler(ApiError)
    async def handle_api_error(_: Request, exc: ApiError) -> JSONResponse:
        return _error_response(exc.status_code, exc.code, exc.message, exc.detail)

    @app.exception_handler(ConfigError)
    async def handle_config_error(_: Request, exc: ConfigError) -> JSONResponse:
        return _error_response(500, "CONFIG_ERROR", str(exc), None)

    @app.get("/healthz", tags=["ops"])
    def healthz() -> dict:
        return {"status": "ok", "config": resolved.describe()}

    app.include_router(review_router)
    return app


app = create_app()
