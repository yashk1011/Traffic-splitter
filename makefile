PYTHON := python3
VENV := .venv
PIP := $(VENV)/bin/pip
PY := $(VENV)/bin/python

setup:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install -U pip
	$(PIP) install -r requirements.txt

demo: stop
	$(PY) -m src.run_all

run-blue:
	$(PY) -m src.serve_payment --port 8001 --fail-rate 0.0 --base-delay-ms 40 --jitter-ms 20

run-canary:
	$(PY) -m src.serve_payment --port 8002 --fail-rate 0.02 --base-delay-ms 80 --jitter-ms 40

run-router:
	$(PY) -m src.router

run-controller:
	$(PY) -m src.controller

run-load:
	$(PY) -m src.loadgen

stop:
	@pkill -f "src.run_all" || true
	@pkill -f "src.router" || true
	@pkill -f "src.serve_payment" || true