import random
import time
from collections import deque
from typing import Deque, Tuple
from fastapi import FastAPI, Query
from pydantic import BaseModel

class RollingStats:
	def __init__(self, window_seconds: int = 600) -> None:
		self.window_seconds = window_seconds
		self.events: Deque[Tuple[float, bool, float]] = deque()

	def add(self, success: bool, latency_ms: float) -> None:
		now = time.time()
		self.events.append((now, success, latency_ms))
		self._prune(now)

	def _prune(self, now: float) -> None:
		threshold = now - self.window_seconds
		while self.events and self.events[0][0] < threshold:
			self.events.popleft()

	def sample(self, short_seconds: int = 120) -> dict:
		now = time.time()
		self._prune(now)
		def compute(events):
			total = len(events)
			success = sum(1 for _, s, _ in events if s)
			latencies = sorted([lat for _, _, lat in events])
			def pct(p):
				if not latencies:
					return 0.0
				k = max(0, min(len(latencies) - 1, int(round((p / 100.0) * (len(latencies) - 1)))))
				return latencies[k]
			return {
				"count": total,
				"success": success,
				"success_rate": (success / total) * 100.0 if total else 100.0,
				"p95_ms": pct(95),
				"p99_ms": pct(99),
			}
		short_events = [e for e in self.events if e[0] >= now - short_seconds]
		return {
			"short": compute(short_events),
			"long": compute(list(self.events)),
		}

def create_app(fail_rate: float, base_delay_ms: int, jitter_ms: int) -> FastAPI:
	app = FastAPI(title="payment-sim")
	stats = RollingStats(window_seconds=600)

	class ChargeResponse(BaseModel):
		ok: bool
		amount: float
		backend: str
		latency_ms: float

	@app.get("/charge", response_model=ChargeResponse)
	async def charge(amount: float = Query(100.0), backend: str = Query("unknown")):
		start = time.time()
		# Simulate latency
		delay = max(0, base_delay_ms + random.randint(-jitter_ms, jitter_ms))
		time.sleep(delay / 1000.0)
		# Simulate errors
		success = random.random() >= fail_rate
		latency_ms = (time.time() - start) * 1000.0
		stats.add(success, latency_ms)
		return ChargeResponse(ok=success, amount=amount, backend=backend, latency_ms=latency_ms)

	@app.get("/metrics")
	async def metrics():
		return stats.sample()

	return app