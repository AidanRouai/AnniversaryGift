#!/bin/sh
# Fill the site with made-up photos. Your real photos and selections are not touched.
set -e
npx tsx scripts/emit-config.ts wrapped.config.example.ts fixture/out/config.json
export PYTHONPATH=pipeline
.venv/bin/python fixture/make_fixture.py fixture/out
set -- --config fixture/out/config.json --photos fixture/out/photos --work fixture/out/work --library fixture/out/library.json --geo fixture/out/geo --source fixture "$@"
.venv/bin/python -m wrapped.cli scan "$@"
.venv/bin/python -m wrapped.cli media "$@" --auto
