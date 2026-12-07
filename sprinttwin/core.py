"""Domain operations. The caller supplies one transaction and serializes project writes."""
from datetime import date, datetime, timezone
from uuid import uuid4


class Problem(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def now():
    return datetime.now(timezone.utc).isoformat()


def one(db, sql, **params):
    rows = db(sql, params)
    if not rows:
        raise Problem(404, "Resource not found")
    return rows[0]


def create_project(db, name):
    key = str(uuid4())
    db("INSERT INTO projects(id,name) VALUES (:id,:name)", dict(id=key, name=name))
    return dict(id=key, name=name)


def project(db, pid):
    return one(db, "SELECT * FROM projects WHERE id=:pid", pid=pid)


def task(db, pid, tid):
    return one(db, "SELECT * FROM tasks WHERE project_id=:p AND id=:t", p=pid, t=tid)


def create_task(db, pid, title, points, kind="story", priority="normal"):
    project(db, pid)
    if not title.strip() or points not in (1, 2, 3, 5, 8, 13):
        raise Problem(422, "Invalid title or points")
    tid = str(uuid4())
    db("""INSERT INTO tasks(id,project_id,title,points,kind,priority)
          VALUES (:t,:p,:title,:points,:kind,:priority)""",
       dict(t=tid, p=pid, title=title.strip(), points=points, kind=kind, priority=priority))
    return task(db, pid, tid)


def move_to(db, pid, tid, status, version, actor):
    old = task(db, pid, tid)
    transitions = {"To Do": {"In Progress"}, "In Progress": {"Review"},
                   "Review": {"In Progress", "Done"}, "Done": set()}
    if not old["sprint_id"] or old["version"] != version or status not in transitions[old["status"]]:
        raise Problem(409, "Transition, sprint or version conflict")
    active(db, pid, old["sprint_id"])
    db("UPDATE tasks SET status=:s, version=version+1 WHERE id=:t", dict(s=status, t=tid))
    db("""INSERT INTO history(task_id,version,actor,at_utc,old_status,new_status)
          VALUES (:t,:v,:a,:at,:old,:new)""",
       dict(t=tid, v=version+1, a=actor, at=now(), old=old["status"], new=status))
    return task(db, pid, tid)


def task_history(db, pid, tid):
    task(db, pid, tid)
    return db("SELECT * FROM history WHERE task_id=:t ORDER BY version", dict(t=tid))


def sprint(db, pid, sid):
    return one(db, "SELECT * FROM sprints WHERE id=:s AND project_id=:p", s=sid, p=pid)


def active(db, pid, sid):
    item = sprint(db, pid, sid)
    if item["state"] != "active":
        raise Problem(409, "Sprint already closed")
    return item

