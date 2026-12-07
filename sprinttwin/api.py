from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy.exc import SQLAlchemyError

from . import core, db, forecast, planning
from .telemetry import measures

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Role = Literal["owner", "master", "developer"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ProjectIn(Input):
    name: Name


class TaskIn(Input):
    title: Name
    points: Literal[1, 2, 3, 5, 8, 13]
    kind: Literal["story", "bug", "task"] = "story"
    priority: Literal["low", "normal", "high"] = "normal"


class Move(Input):
    status: Literal["To Do", "In Progress", "Review", "Done"]
    version: int = Field(ge=1)


class SprintIn(Input):
    goal: Name
    start: date
    end: date
    team: int = Field(ge=1, le=100)


class Close(Input):
    closed: date


def allow(*allowed):
    def authorize(x_role: Annotated[Role, Header()],
                  x_actor: Annotated[Name, Header()]):
        if x_role not in allowed:
            raise HTTPException(403, "Role cannot perform this action")
        return x_actor
    return Depends(authorize)


def build(target):
    @asynccontextmanager
    async def lifespan(app):
        db.migrate(target)
        yield

    app = FastAPI(title="SprintTwin", version="1.0", lifespan=lifespan)

    @app.exception_handler(core.Problem)
    async def problem(request: Request, exc: core.Problem):
        return JSONResponse({"detail": str(exc)}, status_code=exc.status)

    @app.middleware("http")
    async def observe(request, call_next):
        from time import perf_counter
        started = perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            route = getattr(request.scope.get("route"), "path", "unmatched")
            if route != "/metrics":
                measures.http(request.method, route, status, perf_counter()-started)

    @app.get("/health")
    def health():
        try:
            with db.transaction(target) as query:
                query("SELECT 1", {})
        except SQLAlchemyError:
            raise HTTPException(503, "Database unavailable")
        return {"status": "ok", "database": "ok"}

    @app.get("/metrics", response_class=PlainTextResponse)
    def metrics():
        return PlainTextResponse(measures.render(), media_type="text/plain; version=0.0.4")

    @app.post("/projects", status_code=201)
    def create(data: ProjectIn, actor=allow("owner")):
        with db.transaction(target) as q:
            return core.create_project(q, data.name)

    @app.get("/projects/{p}")
    def project(p: str, actor=allow("owner","master","developer")):
        with db.transaction(target) as q:
            return core.project(q, p)

    @app.post("/projects/{p}/tasks", status_code=201)
    def add_task(p: str, data: TaskIn, actor=allow("owner")):
        with db.transaction(target,p) as q:
            return core.create_task(q,p,**data.model_dump())

    @app.get("/projects/{p}/tasks")
    def board(p: str, actor=allow("owner","master","developer")):
        with db.transaction(target) as q:
            core.project(q,p)
            return q("SELECT * FROM tasks WHERE project_id=:p ORDER BY title,id",dict(p=p))

    @app.get("/projects/{p}/tasks/{t}")
    def task(p: str, t: str, actor=allow("owner","master","developer")):
        with db.transaction(target) as q:
            return core.task(q,p,t)

    @app.patch("/projects/{p}/tasks/{t}/status")
    def move(p: str, t: str, data: Move, actor=allow("developer")):
        with db.transaction(target,p) as q:
            item = core.move_to(q,p,t,data.status,data.version,actor)
        measures.event("transitions", item["status"])
        return item

    @app.get("/projects/{p}/tasks/{t}/history")
    def history(p: str, t: str, actor=allow("owner","master","developer")):
        with db.transaction(target) as q:
            return core.task_history(q,p,t)

    @app.post("/projects/{p}/sprints", status_code=201)
    def open_sprint(p: str, data: SprintIn, actor=allow("master")):
        with db.transaction(target,p) as q:
            return planning.open_sprint(q,p,**data.model_dump())

    @app.get("/projects/{p}/sprints/{s}")
    def sprint(p: str, s: str, actor=allow("owner","master","developer")):
        with db.transaction(target) as q:
            return core.sprint(q,p,s)

    @app.put("/projects/{p}/sprints/{s}/tasks/{t}")
    def include(p: str, s: str, t: str, actor=allow("master")):
        with db.transaction(target,p) as q:
            return planning.roster(q,p,s,t,True)

    @app.delete("/projects/{p}/sprints/{s}/tasks/{t}")
    def exclude(p: str, s: str, t: str, actor=allow("master")):
        with db.transaction(target,p) as q:
            return planning.roster(q,p,s,t,False)

    @app.post("/projects/{p}/sprints/{s}/close")
    def close(p: str, s: str, data: Close, actor=allow("master")):
        with db.transaction(target,p) as q:
            result = planning.close_sprint(q,p,s,data.closed)
        measures.event("closures", "closed")
        return result

    @app.post("/projects/{p}/sprints/{s}/forecast")
    def predict(p: str, s: str, actor=allow("owner","master")):
        with db.transaction(target,p) as q:
            result = forecast.capture(q,p,s)
        measures.event("forecasts", result["quality"])
        return result

    return app


app = build(db.engine)

