#!/usr/bin/env bash
set -eu
# Avoid a readline import crash on macOS with an Anaconda Python base.
python -c 'import sys;sys.modules["readline"]=None;import pytest;sys.exit(pytest.main(["tests","-q"]))'
python -m evals.run
PYTHONPATH=. python tests/mcp_smoke.py
