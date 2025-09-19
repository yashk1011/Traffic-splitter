import argparse
import uvicorn
from .payment_sim import create_app

def main():
	parser = argparse.ArgumentParser()
	parser.add_argument("--port", type=int, default=8001)
	parser.add_argument("--fail-rate", type=float, default=0.02)
	parser.add_argument("--base-delay-ms", type=int, default=80)
	parser.add_argument("--jitter-ms", type=int, default=40)
	args = parser.parse_args()
	app = create_app(args.fail_rate, args.base_delay_ms, args.jitter_ms)
	uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="info")

if __name__ == "__main__":
	main()