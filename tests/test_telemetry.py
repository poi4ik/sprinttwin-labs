import unittest
from sprinttwin.telemetry import Measures


class Telemetry(unittest.TestCase):
    def test_prometheus_text(self):
        sample = Measures()
        sample.http("GET","/health",200,.03)
        sample.http("GET","/health",200,.05)
        sample.event("forecasts","insufficient")
        output = sample.render()
        self.assertIn('sprinttwin_http_requests_total{method="GET",route="/health",status="200"} 2',output)
        self.assertIn('sprinttwin_http_seconds_total{method="GET",route="/health"} 0.08',output)
        self.assertIn('sprinttwin_events_total{operation="forecasts",outcome="insufficient"} 1',output)

