import json
import unittest
from datetime import date, timedelta
from sprinttwin import core, planning, forecast
from tests.support import SQLite, START, history_rows, scenario


class Storage(unittest.TestCase):
    def setUp(self):
        self.store = SQLite()
        self.addCleanup(self.store.conn.close)

    def test_T1_T2_full_cycle(self):
        with self.store.transaction() as q:
            self.assertEqual(scenario(q),dict(plan=8,actual=5,task_count=2,history=3,
                             versions=[3,4,5],backlog=True,forecast="insufficient"))

    def test_T2_second_active_and_cross_project(self):
        with self.store.transaction() as q:
            p = core.create_project(q,"A")["id"]
            other = core.create_project(q,"B")["id"]
            s = planning.open_sprint(q,p,"A",START,START+timedelta(days=2),2)["id"]
            t = core.create_task(q,other,"B",3)["id"]
            for action, code in [(lambda: planning.open_sprint(q,p,"B",START,START+timedelta(days=2),2),409),
                                 (lambda: planning.roster(q,p,s,t,True),404)]:
                with self.assertRaises(core.Problem) as e:
                    action()
                self.assertEqual(e.exception.status,code)
            self.assertEqual(core.sprint(q,p,s)["plan"],0)

    def test_T1_rollback_after_history_failure(self):
        with self.store.transaction() as q:
            p = core.create_project(q,"A")["id"]
            s = planning.open_sprint(q,p,"A",START,START+timedelta(days=2),2)["id"]
            t = core.create_task(q,p,"Card",3)["id"]
            planning.roster(q,p,s,t,True)
        with self.assertRaises(RuntimeError), self.store.transaction() as q:
            def fault(sql,params):
                if "INSERT INTO history" in sql:
                    raise RuntimeError("Simulated storage interruption")
                return q(sql,params)
            core.move_to(fault,p,t,"In Progress",2,"dev")
        with self.store.transaction() as q:
            self.assertEqual(core.task(q,p,t)["status"],"To Do")
            self.assertEqual(core.task_history(q,p,t),[])

    def test_T3_snapshot_and_time_filter(self):
        with self.store.transaction() as q:
            p = core.create_project(q,"A")["id"]
            for i,row in enumerate(history_rows()):
                q("""INSERT INTO sprints(id,project_id,goal,start_day,end_day,team,state,closed_day,plan,task_count)
                     VALUES (:i,:p,'historical',:start_day,:closed_day,:team,'closed',:closed_day,:plan,:task_count)""",
                  dict(row,i=str(i),p=p))
            s = planning.open_sprint(q,p,"live",date(2026,6,1),date(2026,6,16),3)["id"]
            for n in (3,5):
                t = core.create_task(q,p,"Task",n)["id"]
                planning.roster(q,p,s,t,True)
            result = forecast.capture(q,p,s)
            saved = q("SELECT snapshot FROM forecasts WHERE id=:i",dict(i=result["id"]))[0]
            self.assertEqual(json.loads(saved["snapshot"])["date"],"2026-06-16")
            self.assertEqual(result["train_n"],12)
            q("UPDATE sprints SET closed_day='2026-06-02' WHERE id='14'",{})
            again = forecast.capture(q,p,s)
            self.assertEqual(again["train_n"]+again["test_n"],14)
            self.assertNotEqual(again["id"],result["id"])

