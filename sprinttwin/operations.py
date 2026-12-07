from . import core, forecast, planning
from .telemetry import measures


def move(transaction, pid, tid, status, version, actor):
    with transaction as q:
        result = core.move_to(q, pid, tid, status, version, actor)
    measures.event("transitions", result["status"])
    return result


def close(transaction, pid, sid, closed):
    with transaction as q:
        result = planning.close_sprint(q, pid, sid, closed)
    measures.event("closures", "closed")
    return result


def predict(transaction, pid, sid):
    with transaction as q:
        result = forecast.capture(q, pid, sid)
    measures.event("forecasts", result["quality"])
    return result

