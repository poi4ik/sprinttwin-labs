$ErrorActionPreference = 'Stop'
# Activate the environment containing requirements-test.txt before running.
python -m compileall -q sprinttwin tests
if ($LASTEXITCODE) { exit $LASTEXITCODE }
python -m pytest -v tests/test_unit.py tests/test_sqlite.py tests/test_telemetry.py
if ($LASTEXITCODE) { exit $LASTEXITCODE }
docker compose config --quiet
if ($LASTEXITCODE) { exit $LASTEXITCODE }
python demo.py
exit $LASTEXITCODE

