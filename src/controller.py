import asyncio
import time
import httpx

ROUTER = "http://127.0.0.1:8000"

SUCCESS_SLO = 99.5
P99_SLO_MS = 300.0
RAMP_STEP = 0.10
POLL_SECONDS = 5
HEALTHY_STREAK_FOR_RAMP = 2

def healthy(metrics: dict) -> bool:
	short = metrics["short_2m"]["overall"]
	longw = metrics["long_10m"]["overall"]
	def ok(s): return s["success_rate"] >= SUCCESS_SLO and s["p99_ms"] <= P99_SLO_MS
	return ok(short) and ok(longw)

async def set_weight(client: httpx.AsyncClient, w: float):
	w = max(0.0, min(1.0, w))
	await client.post(f"{ROUTER}/weight", json={"canary_weight": w})

async def main():
	async with httpx.AsyncClient(timeout=5.0) as client:
		healthy_streak = 0
		current = 0.0
		await set_weight(client, current)
		print(f"[controller] start weight={current:.2f}")
		while True:
			try:
				r = await client.get(f"{ROUTER}/metrics")
				m = r.json()
				is_ok = healthy(m)
				short = m["short_2m"]["overall"]
				print(f"[controller] ok={is_ok} succ={short['success_rate']:.2f}% p99={short['p99_ms']:.1f}ms weight={m['weight']['canary_weight']:.2f}")
				if is_ok:
					healthy_streak += 1
					if healthy_streak >= HEALTHY_STREAK_FOR_RAMP and current < 1.0:
						current = round(min(1.0, current + RAMP_STEP), 2)
						await set_weight(client, current)
						print(f"[controller] ramp up to {current:.2f}")
						healthy_streak = 0
				else:
					if current > 0.0:
						current = 0.0
						await set_weight(client, current)
						print(f"[controller] rollback to {current:.2f}")
					healthy_streak = 0
			except Exception as e:
				print(f"[controller] error: {e}")
				healthy_streak = 0
			await asyncio.sleep(POLL_SECONDS)

if __name__ == "__main__":
	asyncio.run(main())