from datetime import date
from uuid import uuid4

from .core import Problem, active, project, sprint, task


def open_sprint(db, pid, goal, start, end, team):
    project(db, pid)
    if start >= end or team < 1:
        raise Problem(422, "Invalid dates or team size")
    if db("SELECT id FROM sprints WHERE project_id=:p AND state='active'", dict(p=pid)):
        raise Problem(409, "Project already has an active sprint")
    sid = str(uuid4())
    db("""INSERT INTO sprints(id,project_id,goal,start_day,end_day,team)
          VALUES (:s,:p,:g,:b,:e,:n)""",
       dict(s=sid, p=pid, g=goal, b=start.isoformat(), e=end.isoformat(), n=team))
    return sprint(db, pid, sid)


def roster(db, pid, sid, tid, include):
    active(db, pid, sid)
    item = task(db, pid, tid)
    if include and item["sprint_id"] is not None or not include and item["sprint_id"] != sid:
        raise Problem(409, "Task membership conflict")
    direction = 1 if include else -1
    db("UPDATE tasks SET sprint_id=:s, version=version+1 WHERE id=:t",
       dict(s=sid if include else None, t=tid))
    db("UPDATE sprints SET plan=plan+:d, task_count=task_count+:n WHERE id=:s",
       dict(d=direction*item["points"], n=direction, s=sid))
    return sprint(db, pid, sid)


def close_sprint(db, pid, sid, closed):
    item = active(db, pid, sid)
    if closed < date.fromisoformat(item["start_day"]) or closed > date.today():
        raise Problem(422, "Closure date outside the permitted interval")
    result = db("""SELECT COALESCE(SUM(points),0) AS actual FROM tasks
                   WHERE sprint_id=:s AND status='Done'""", dict(s=sid))[0]
    db("""UPDATE tasks SET sprint_id=NULL, version=version+1
          WHERE sprint_id=:s AND status<>'Done'""", dict(s=sid))
    db("""UPDATE sprints SET state='closed', closed_day=:d, actual=:a WHERE id=:s""",
       dict(s=sid, d=closed.isoformat(), a=result["actual"]))
    return sprint(db, pid, sid)

