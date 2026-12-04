"""SQLAlchemy 2.x 引擎与会话工厂。"""
from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    """所有业务模型的声明式基类。"""


def build_engine(database_url: str) -> Engine:
    """按配置建引擎（PostgreSQL 16，驱动走 psycopg 3）。"""
    return create_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        future=True,
    )


def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    """会话工厂：不开 autoflush，提交后不失效对象。"""
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, class_=Session)