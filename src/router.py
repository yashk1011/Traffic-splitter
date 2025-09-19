import asyncio
import random
import time
from collections import deque
from typing import Deque, Tuple, Optional
import httpx
from fastapi import FastAPI, Request
from pydantic import BaseModel

BLUE = "http://127.0.0.1:8001"
CANARY = "http://127.0.0.1:8002"

class RouterStats:
	def __init__(self) -> None:
		self.events: Deque[Tuple[float, bool, float, str]] = deque(maxlen=20000)

	def add(self, success: bool, latency_ms: float, backend: str) -> None:
		self.events.append((time.time(), success, latency_ms, backend))

	def sample(self, window_s: int) -> dict:
		now = time.time()
		slice_events = [e for e in self.events if e[0] >= now - window_s]
		return self._compute(slice_events)

	def _compute(self, events):
		def comp(filter_backend: Optional[str]):
			ev = [e for e in events if (filter_backend is None or e[3] == filter_backend)]
			total = len(ev)
			success = sum(1 for _, s, _, _ in ev if s)
			latencies = sorted([lat for _, _, lat, _ in ev])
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
		return {
			"overall": comp(None),
			"blue": comp("blue"),
			"canary": comp("canary"),
		}

class WeightState(BaseModel):
	canary_weight: float

app = FastAPI(title="router")
client = httpx.AsyncClient(timeout=5.0)
weights = WeightState(canary_weight=0.0)
stats = RouterStats()

@app.get("/weight")
async def get_weight():
	return weights.model_dump()

@app.post("/weight")
async def set_weight(body: WeightState):
	global weights
	w = max(0.0, min(1.0, body.canary_weight))
	weights = WeightState(canary_weight=w)
	return weights.model_dump()

@app.get("/metrics")
async def metrics():
	return {
		"short_2m": stats.sample(120),
		"long_10m": stats.sample(600),
		"weight": weights.model_dump(),
	}

@app.get("/charge")
async def charge(amount: float = 100.0):
	target = "canary" if random.random() < weights.canary_weight else "blue"
	base = CANARY if target == "canary" else BLUE
	start = time.time()
	try:
		r = await client.get(f"{base}/charge", params={"amount": amount, "backend": target})
		ok = r.json().get("ok", False)
		lat_ms = (time.time() - start) * 1000.0
		stats.add(ok, lat_ms, target)
		return r.json() | {"via_router": True, "router_weight": weights.canary_weight}
	except Exception:
		lat_ms = (time.time() - start) * 1000.0
		stats.add(False, lat_ms, target)
		return {"ok": False, "amount": amount, "backend": target, "via_router": True, "router_weight": weights.canary_weight}

@app.on_event("shutdown")
async def shutdown_event():
	await client.aclose()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")