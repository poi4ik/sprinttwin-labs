from datetime import timedelta
import pytest
from sqlalchemy import create_engine, inspect
from testcontainers.postgres import PostgresContainer
from sprinttwin import db, core, planning
from tests.support import START, scenario


@pytest.fixture(scope="module")
def pg():
    with PostgresContainer("postgres:16-alpine") as container:
        target = create_engine(container.get_connection_url())
        db.migrate(target)
        yield target
        target.dispose()


def test_schema_idempotent(pg):
    db.migrate(pg)
    assert set(inspect(pg).get_table_names()) >= {"projects","tasks","history","sprints","forecasts"}
    assert "one_active" in {i["name"] for i in inspect(pg).get_indexes("sprints")}


def test_commit_visible_after_reconnect(pg):
    with db.transaction(pg) as q:
        result = scenario(q)
    assert result["plan"] == 8 and result["actual"] == 5
    with db.transaction(pg) as q:
        assert q("SELECT COUNT(*) AS n FROM history WHERE actor='ivan'",{})[0]["n"] == 3


def test_transaction_rollback(pg):
    with db.transaction(pg) as q:
        p = core.create_project(q,"Rollback")["id"]
    with pytest.raises(core.Problem), db.transaction(pg,p) as q:
        planning.open_sprint(q,p,"first",START,START+timedelta(days=8),3)
        planning.open_sprint(q,p,"duplicate",START,START+timedelta(days=8),3)
    with db.transaction(pg) as q:
        assert q("SELECT id FROM sprints WHERE project_id=:p",dict(p=p)) == []

