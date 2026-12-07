"""Prometheus text exposition for a single uvicorn worker."""
from collections import Counter
import json
from threading import Lock


class Measures:
    def __init__(self):
        self.lock = Lock()
        self.requests = Counter()
        self.seconds = Counter()
        self.events = Counter()

    def http(self, method, route, status, seconds):
        with self.lock:
            self.requests[method, route, str(status)] += 1
            self.seconds[method, route] += seconds

    def event(self, operation, outcome):
        with self.lock:
            self.events[operation, outcome] += 1

    def render(self):
        def sample(metric, labels, values, n):
            pairs = ",".join(k+"="+json.dumps(v) for k,v in zip(labels, values))
            return f"{metric}{{{pairs}}} {n}"
        result = []
        with self.lock:
            for name, labels, values in [
                ("sprinttwin_http_requests_total", ["method","route","status"], self.requests),
                ("sprinttwin_http_seconds_total", ["method","route"], self.seconds),
                ("sprinttwin_events_total", ["operation","outcome"], self.events),
            ]:
                result.append(f"# TYPE {name} counter")
                result.extend(sample(name, labels, key, val) for key,val in sorted(values.items()))
        return "\n".join(result)+"\n"


measures = Measures()

