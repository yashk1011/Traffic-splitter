SLO-Driven Canary with Auto-Rollback (Local, No Docker)

Components
- payment-sim blue: FastAPI, low latency, 0% error
- payment-sim canary: FastAPI, tunable latency/error (default 2% errors)
- router: Weighted splitter with overall and per-backend metrics
- controller: SLO-based ramp/rollback (success rate ≥ 99.5%, p99 ≤ 300 ms)
- loadgen: Generates steady traffic

Quick Start
- make setup
- make demo
- Visit http://127.0.0.1:8000/metrics to see SLIs and weight
- curl "http://127.0.0.1:8000/charge?amount=100"

Demo ideas
- Watch canary ramp by staying healthy (reduce canary fail rate by editing serve command).
- Force rollback: temporarily bump canary failure by running:
  - python -m src.serve_payment --port 8002 --fail-rate 0.2 --base-delay-ms 120 --jitter-ms 60
  - Stop the old canary process first (find PID); controller will drop weight to 0.

Tuning
- SUCCESS_SLO, P99_SLO_MS, RAMP_STEP in src/controller.py
- TARGET_RPS in src/loadgen.py