CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY, name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sprints (
    id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
    goal TEXT NOT NULL, start_day TEXT NOT NULL, end_day TEXT NOT NULL,
    team INTEGER NOT NULL CHECK(team > 0), state TEXT NOT NULL DEFAULT 'active',
    closed_day TEXT, plan INTEGER NOT NULL DEFAULT 0, actual INTEGER,
    task_count INTEGER NOT NULL DEFAULT 0
);
CREATE UNIQUE INDEX IF NOT EXISTS one_active ON sprints(project_id) WHERE state='active';
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
    title TEXT NOT NULL, kind TEXT NOT NULL, priority TEXT NOT NULL,
    points INTEGER NOT NULL CHECK(points IN (1,2,3,5,8,13)),
    status TEXT NOT NULL DEFAULT 'To Do', sprint_id TEXT REFERENCES sprints(id),
    version INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS tasks_by_project ON tasks(project_id);
CREATE INDEX IF NOT EXISTS tasks_by_sprint ON tasks(sprint_id);
CREATE TABLE IF NOT EXISTS history (
    task_id TEXT NOT NULL REFERENCES tasks(id), version INTEGER NOT NULL,
    actor TEXT NOT NULL, at_utc TEXT NOT NULL, old_status TEXT NOT NULL,
    new_status TEXT NOT NULL, PRIMARY KEY(task_id,version)
);
CREATE TABLE IF NOT EXISTS forecasts (
    id TEXT PRIMARY KEY, sprint_id TEXT NOT NULL REFERENCES sprints(id),
    at_utc TEXT NOT NULL, snapshot TEXT NOT NULL
);
