import os
import signal
import subprocess
import sys
import time
import threading

PY = sys.executable

def run_sub(cmd, env=None):
	return subprocess.Popen(cmd, env=env or os.environ.copy())

def start_services():
	procs = []
	# blue: healthy baseline
	procs.append(run_sub([PY, "-m", "src.serve_payment", "--port", "8001", "--fail-rate", "0.0", "--base-delay-ms", "40", "--jitter-ms", "20"]))
	# canary: slightly worse defaults; will trigger rollback if made worse later
	procs.append(run_sub([PY, "-m", "src.serve_payment", "--port", "8002", "--fail-rate", "0.02", "--base-delay-ms", "80", "--jitter-ms", "40"]))
	# router
	procs.append(run_sub([PY, "-m", "src.router"]))
	time.sleep(1.5)
	# controller
	procs.append(run_sub([PY, "-m", "src.controller"]))
	# loadgen
	procs.append(run_sub([PY, "-m", "src.loadgen"]))
	return procs

def main():
	procs = start_services()
	print("[run_all] services started. Router at http://127.0.0.1:8000")
	print("[run_all] press Ctrl+C to stop.")
	try:
		while True:
			time.sleep(1)
	except KeyboardInterrupt:
		print("\n[run_all] stopping...")
		for p in procs:
			try:
				p.terminate()
			except Exception:
				pass
		time.sleep(1.0)
		for p in procs:
			try:
				p.kill()
			except Exception:
				pass

if __name__ == "__main__":
	main()