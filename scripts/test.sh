#!/bin/sh
# Independent suites, run side by side. Fails if any of them fails.
.venv/bin/python -m pytest -q pipeline/tests/test_units.py & a=$!
.venv/bin/python -m pytest -q pipeline/tests/test_fixture.py & b=$!
npx tsx --test src/lib/*.test.ts & c=$!
npx tsc --noEmit & d=$!
status=0
for job in $a $b $c $d; do wait $job || status=1; done
exit $status
