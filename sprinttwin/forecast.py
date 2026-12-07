import json
from datetime import date, timedelta
from math import ceil
from uuid import uuid4

import numpy as np

from .core import active, now


def quality(n, r2, mae):
    if n >= 10 and r2 is not None and r2 >= .70 and mae is not None and mae <= 1:
        return "reliable"
    return "indicative"


def features(row):
    return [1.0, row["plan"], row["task_count"], row["team"]]


def estimate(rows, current):
    # Histories are already ordered. A future holdout never enters the fit.
    split = len(rows) * 4 // 5
    if split < 4:
        return dict(quality="insufficient", train_n=split, date=None)
    x = np.asarray([features(row) for row in rows], dtype=float)
    y = np.asarray([(date.fromisoformat(row["closed_day"]) -
                     date.fromisoformat(row["start_day"])).days for row in rows])
    coefficients, _, rank, _ = np.linalg.lstsq(x[:split], y[:split], rcond=None)
    if rank < 4:
        return dict(quality="insufficient", train_n=split, date=None)
    actual = y[split:]
    errors = actual - x[split:] @ coefficients
    variance = float(((actual - actual.mean()) ** 2).sum())
    r2 = 1 - float((errors ** 2).sum())/variance if variance > 0 else None
    mae = float(np.abs(errors).mean())
    days = max(1, ceil(round(float(np.dot(features(current), coefficients)), 10)))
    start = date.fromisoformat(current["start_day"])
    if days > (date.max - start).days:
        return dict(quality="insufficient", train_n=split, date=None, reason="date_out_of_range")
    end = start + timedelta(days=days)
    return dict(model="ols-v1", coefficients=coefficients.tolist(), features=features(current)[1:],
                train_n=split, test_n=len(rows)-split, r2=r2, mae=mae,
                quality=quality(split, r2, mae), days=days, date=end.isoformat(),
                late=end > date.fromisoformat(current["end_day"]))


def capture(db, pid, sid):
    current = active(db, pid, sid)
    rows = db("""SELECT * FROM sprints WHERE project_id=:p AND state='closed'
                 AND closed_day<:b ORDER BY closed_day,start_day,id""",
              dict(p=pid, b=current["start_day"]))
    result = estimate(rows, current)
    if result["date"] is not None:
        key = str(uuid4())
        db("INSERT INTO forecasts(id,sprint_id,at_utc,snapshot) VALUES (:i,:s,:t,:v)",
           dict(i=key, s=sid, t=now(), v=json.dumps(result, allow_nan=False)))
        result["id"] = key
    return result

