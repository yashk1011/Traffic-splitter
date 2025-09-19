import asyncio
import time
import httpx

ROUTER = "http://127.0.0.1:8000"
TARGET_RPS = 20

async def worker(client: httpx.AsyncClient):
	while True:
		try:
			await client.get(f"{ROUTER}/charge", params={"amount": 100})
		except Exception:
			pass

async def main():
	async with httpx.AsyncClient(timeout=3.0) as client:
		workers = []
		interval = 1.0 / max(1, TARGET_RPS)
		for _ in range(TARGET_RPS):
			workers.append(asyncio.create_task(worker(client)))
			await asyncio.sleep(interval)
		print(f"[loadgen] started {TARGET_RPS} rps")
		while True:
			await asyncio.sleep(5)

if __name__ == "__main__":
	asyncio.run(main())