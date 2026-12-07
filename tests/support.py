from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path
import sqlite3

from sprinttwin import core, forecast, planning

START = date(2025, 1, 1)


def history_rows(count=15):
    # Independent predictors; a known target lets us check the recovered model.
    rows = []
    for i in range(count):
        tasks = 1 + i % 4
        plan = tasks + i % 5
        team = 2 + i % 3
        start = START + timedelta(days=30*i)
        days = 2 + plan + tasks + team
        rows.append(dict(start_day=start.isoformat(), closed_day=(start+timedelta(days=days)).isoformat(),
                         plan=plan, task_count=tasks, team=team))
    return rows


CURRENT = dict(plan=8, task_count=2, team=3, start_day="2026-06-01", end_day="2026-06-16")


class SQLite:
    def __init__(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys=ON")
        sql = Path(core.__file__).with_name("schema.sql").read_text(encoding="utf-8")
        self.conn.executescript(sql)

    @contextmanager
    def transaction(self):
        def query(sql, params):
            return [dict(r) for r in self.conn.execute(sql, params)]
        with self.conn:
            yield query


def scenario(q):
    p = core.create_project(q, "Команда А")["id"]
    s = planning.open_sprint(q,p,"Поставка",START,START+timedelta(days=14),3)["id"]
    a = core.create_task(q,p,"История",5)["id"]
    b = core.create_task(q,p,"Фильтр",3)["id"]
    for t in (a,b):
        planning.roster(q,p,s,t,True)
    versions = []
    for status in ("In Progress","Review","Done"):
        old = core.task(q,p,a)
        versions.append(core.move_to(q,p,a,status,old["version"],"ivan")["version"])
    insufficient = forecast.capture(q,p,s)
    closed = planning.close_sprint(q,p,s,START+timedelta(days=10))
    return dict(plan=closed["plan"],actual=closed["actual"],task_count=closed["task_count"],
                history=len(core.task_history(q,p,a)),versions=versions,
                backlog=core.task(q,p,b)["sprint_id"] is None,forecast=insufficient["quality"])

