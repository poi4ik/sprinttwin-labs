import unittest

from sprinttwin import core, forecast, planning
from tests.support import CURRENT, START, history_rows


class Unit(unittest.TestCase):
    def test_T1_missing_resource(self):
        with self.assertRaises(core.Problem) as e:
            core.task(lambda *_: [], "p", "t")
        self.assertEqual(e.exception.status, 404)

    def test_T1_skip_review(self):
        row = dict(status="In Progress", sprint_id="s", version=3)
        calls = []
        def read_only(sql, params):
            calls.append(sql)
            return [row]
        with self.assertRaises(core.Problem) as e:
            core.move_to(read_only,"p","t","Done",3,"dev")
        self.assertEqual(e.exception.status,409)
        self.assertEqual(len(calls),1)

    def test_T1_stale_version(self):
        old = dict(status="Review", sprint_id="s", version=4)
        with self.assertRaises(core.Problem) as e:
            core.move_to(lambda *_: [old],"p","t","Done",3,"dev")
        self.assertEqual(e.exception.status,409)

    def test_T2_equal_dates(self):
        with self.assertRaises(core.Problem) as e:
            planning.open_sprint(lambda *_: [{"id":"p"}],"p","goal",START,START,3)
        self.assertEqual(e.exception.status,422)

    def test_T2_closed_sprint_rejected(self):
        with self.assertRaises(core.Problem) as e:
            core.active(lambda *_: [{"state":"closed"}],"p","s")
        self.assertEqual(e.exception.status,409)

    def test_T3_quality_boundary(self):
        self.assertEqual(forecast.quality(10,.70,1.0),"reliable")

    def test_T3_weak_quality(self):
        for values in [(9,.70,1),(10,.69,1),(10,.70,1.01),(10,None,1),(10,.70,None)]:
            with self.subTest(values=values):
                self.assertEqual(forecast.quality(*values),"indicative")

    def test_T3_empty_and_singular_history(self):
        for rows in [[], history_rows(1)*15]:
            self.assertIsNone(forecast.estimate(rows,CURRENT)["date"])

    def test_T3_calendar_limit(self):
        row = dict(CURRENT,start_day="9999-12-30",end_day="9999-12-31")
        result = forecast.estimate(history_rows(),row)
        self.assertIsNone(result["date"])
        self.assertEqual(result["reason"],"date_out_of_range")

    def test_T3_known_model(self):
        result = forecast.estimate(history_rows(),CURRENT)
        self.assertEqual((result["train_n"],result["test_n"],result["days"]),(12,3,15))
        self.assertEqual(result["date"],"2026-06-16")
        self.assertEqual(result["quality"],"reliable")
        self.assertFalse(result["late"])

    def test_T3_holdout_isolation(self):
        rows = history_rows()
        baseline = forecast.estimate(rows,CURRENT)
        rows[-1]["closed_day"] = "2026-05-30"
        changed = forecast.estimate(rows,CURRENT)
        self.assertEqual(changed["coefficients"],baseline["coefficients"])
        self.assertGreater(changed["mae"],1)
        self.assertEqual(changed["quality"],"indicative")

