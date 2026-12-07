import os
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine, text

from .core import project

SCHEMA = Path(__file__).with_name("schema.sql")
engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///sprinttwin.sqlite"), pool_pre_ping=True)


def migrate(target):
    with target.begin() as conn:
        for statement in SCHEMA.read_text(encoding="utf-8").split(";"):
            if statement.strip():
                conn.execute(text(statement))


@contextmanager
def transaction(target, pid=None):
    with target.begin() as conn:
        if target.dialect.name == "sqlite":
            conn.exec_driver_sql("PRAGMA foreign_keys=ON")
            # Reserve the sole SQLite writer before reading version or membership.
            conn.exec_driver_sql("BEGIN IMMEDIATE")

        def execute(sql, params):
            result = conn.execute(text(sql), params)
            return [dict(row) for row in result.mappings()] if result.returns_rows else []

        if pid is not None:
            if target.dialect.name == "postgresql":
                from .core import one
                one(execute, "SELECT id FROM projects WHERE id=:pid FOR UPDATE", pid=pid)
            else:
                project(execute, pid)
        yield execute

