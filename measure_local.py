"""Offline line coverage from the Python standard library (not pytest-cov)."""
from pathlib import Path
import trace
import unittest

from tests import test_unit, test_sqlite, test_telemetry

if __name__ == "__main__":
    loader = unittest.TestLoader()
    tests = unittest.TestSuite(loader.loadTestsFromModule(m) for m in (test_unit,test_sqlite,test_telemetry))
    tracer = trace.Trace(count=True,trace=False)
    result = tracer.runfunc(unittest.TextTestRunner(verbosity=0).run,tests)
    if not result.wasSuccessful():
        raise SystemExit(1)
    counts = {(Path(file).resolve(),line) for file,line in tracer.results().counts}
    total = hit = 0
    for p in sorted(Path("sprinttwin").glob("*.py")):
        executable = set(trace._find_executable_linenos(str(p)))
        observed = {n for n in executable if (p.resolve(),n) in counts}
        total += len(executable)
        hit += len(observed)
        print(f"{p.name:20} {len(observed):3} / {len(executable):3}")
    print(f"ALL {hit}/{total} = {100*hit/total:.1f}%; imports before tracing count as unobserved")

