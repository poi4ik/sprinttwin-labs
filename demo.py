"""Offline scenario B: same command handlers, SQLite and text exposition."""
import json
from datetime import timedelta
from sprinttwin import core, operations, planning, forecast
from sprinttwin.telemetry import measures
from tests.support import CURRENT, START, SQLite, history_rows


def main():
    store = SQLite()
    try:
        with store.transaction() as q:
            p = core.create_project(q, "Команда SprintTwin")["id"]
            s = planning.open_sprint(q,p,"Выпуск",START,START+timedelta(days=14),3)["id"]
            a = core.create_task(q,p,"История",5)["id"]
            b = core.create_task(q,p,"Фильтр",3)["id"]
            for t in (a,b):
                planning.roster(q,p,s,t,True)
        print("BEFORE\n"+measures.render())
        version = 2
        for state in ["In Progress", "Review", "Done"]:
            if state == "Review":
                try:
                    operations.move(store.transaction(),p,a,"Done",version,"ivan")
                except core.Problem as exc:
                    print("Rejected direct In Progress -> Done:", exc.status)
            item = operations.move(store.transaction(),p,a,state,version,"ivan")
            version = item["version"]
        missing = operations.predict(store.transaction(),p,s)
        closed = operations.close(store.transaction(),p,s,START+timedelta(days=10))
        with store.transaction() as q:
            print("History:", [r["new_status"] for r in core.task_history(q,p,a)])
            print("Backlog:", core.task(q,p,b)["sprint_id"] is None)
        print("Plan / actual:", closed["plan"], closed["actual"])
        print("Forecast without history:", json.dumps(missing))
        print("Synthetic validation fixture:", json.dumps(forecast.estimate(history_rows(),CURRENT)))
        print("AFTER\n"+measures.render())
    finally:
        store.conn.close()


if __name__ == "__main__":
    main()

