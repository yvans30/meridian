import argparse
import json
import os
import sys

import uvicorn

from meridian.api.app import app


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="meridian.api", description="Serve the timeline over HTTP, locally")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--openapi", action="store_true", help="print the API contract and exit")
    args = parser.parse_args(argv)
    if args.openapi:
        print(json.dumps(app.openapi(), indent=2, ensure_ascii=False))
        return 0
    if not os.environ.get("DATABASE_URL"):
        print("missing environment variable: DATABASE_URL", file=sys.stderr)
        return 2
    uvicorn.run(app, host="127.0.0.1", port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
